"""실험 전체를 돌려 results/*.csv 를 만든다.

    python -m strsearch.bench            # 전체 (이 보고서의 숫자, 약 20~30분)
    python -m strsearch.bench --quick    # 빠른 확인용 (작은 크기, 1분 안쪽, results/quick/에 저장)
    python -m strsearch.bench --only growth,worst

측정 규칙 (모든 실험 공통)
- 같은 입력 문자열을 네 방식에 그대로 넘긴다 (같은 언어·같은 프로세스·같은 컴퓨터).
- 시간: 계수기 없는 판을 time.perf_counter로 잰다. 반복마다 gc를 끈다.
  REPS번 반복해 중앙값(median)과 최솟값(min)을 적는다.
- 횟수: 계수기 있는 판을 한 번 돌린다 (입력이 같으면 횟수는 매번 같다).
- 정확성: 모든 입력에서 두 판의 결과를 str.find 정답과 대조하고, 틀리면 멈춘다.
"""

from __future__ import annotations

import argparse
import csv
import gc
import inspect
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

from . import algorithms as A
from . import datagen as D

RESULTS = Path(__file__).resolve().parent.parent / "results"
SEED = 42
ALGOS = list(A.ALGORITHMS)


def timed(fn, *args, reps: int) -> tuple[float, float, object]:
    times = []
    out = None
    for _ in range(reps):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter()
        out = fn(*args)
        t1 = time.perf_counter()
        gc.enable()
        times.append(t1 - t0)
    return statistics.median(times), min(times), out


def measure(t: str, p: str, reps: int, extra: dict, rows: list,
            with_find: bool = True) -> None:
    """한 입력(t, p)에서 네 방식(+ str.find)을 재고 rows에 한 줄씩 붙인다."""
    want = A.reference(t, p)
    for name in ALGOS:
        fast, counted = A.ALGORITHMS[name]
        med, mn, got = timed(fast, t, p, reps=reps)
        res, st = counted(t, p)
        if got != want or res != want:
            raise SystemExit(f"틀린 결과: {name} {extra}")
        rows.append({**extra, "algo": name, "n": len(t), "m": len(p),
                     "time_med_s": med, "time_min_s": mn,
                     "comparisons": st.comparisons, "windows": st.windows,
                     "hash_hits": st.hash_hits, "table_size": st.table_size,
                     "matches": len(want)})
    if with_find:
        med, mn, _ = timed(A.reference, t, p, reps=reps)
        rows.append({**extra, "algo": "str_find", "n": len(t), "m": len(p),
                     "time_med_s": med, "time_min_s": mn, "comparisons": "",
                     "windows": "", "hash_hits": "", "table_size": "",
                     "matches": len(want)})


OUT_DIR = RESULTS  # --quick이면 results/quick/ (본 결과를 덮어쓰지 않도록)


def save(name: str, rows: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"  -> {path.relative_to(RESULTS.parent)} ({len(rows)}줄)", flush=True)


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------------------

def exp_growth(cfg) -> None:
    """실험 1: 텍스트 길이 n을 10배씩 키운다 (무작위 텍스트, 패턴 있음, m=16)."""
    rows = []
    for sigma in (2, 4, 26, 256):
        for n in cfg.ns:
            t = D.random_text(n, sigma, SEED)
            p = D.present_pattern(t, 16, SEED)
            log(f"growth σ={sigma} n={n:,}")
            measure(t, p, cfg.reps, {"sigma": sigma, "case": "present"}, rows)
    save("growth", rows)


def exp_pattern(cfg) -> None:
    """실험 2: 패턴 길이 m을 바꾼다 (n 고정, 패턴 있음/없음)."""
    rows = []
    for sigma in (2, 4, 26, 256):
        t = D.random_text(cfg.n_mid, sigma, SEED)
        for m in (4, 8, 16, 64, 256):
            cases = {"present": D.present_pattern(t, m, SEED + m),
                     "absent": D.absent_pattern(t, m, D.ALPHABETS[sigma], SEED + m)}
            for case, p in cases.items():
                if p is None:
                    log(f"pattern σ={sigma} m={m} {case}: 만들 수 없어 생략")
                    continue
                log(f"pattern σ={sigma} m={m} {case}")
                measure(t, p, cfg.reps, {"sigma": sigma, "case": case}, rows)
    save("pattern", rows)


def exp_worst(cfg) -> None:
    """실험 3: 일부러 나쁜 입력. aⁿ / aᵐ⁻¹b 와 aⁿ / aᵐ."""
    rows = []
    makers = {"a^n / a^(m-1)b": D.worst_mismatch, "a^n / a^m": D.worst_all_match}
    for case, make in makers.items():
        for n in cfg.ns_worst:
            t, p = make(n, 16)
            log(f"worst {case} n={n:,} m=16")
            measure(t, p, cfg.reps, {"case": case, "sweep": "n"}, rows)
        for m in (4, 8, 16, 64, 256):
            t, p = make(cfg.n_worst_m, m)
            log(f"worst {case} n={cfg.n_worst_m:,} m={m}")
            measure(t, p, cfg.reps, {"case": case, "sweep": "m"}, rows)
    save("worst", rows)


def exp_novel(cfg) -> None:
    """실험 4: 실제 영어 소설(Emma, 887,071 글자)."""
    rows = []
    t = D.novel_text()
    if cfg.quick:
        t = t[:100_000]
    alphabet = "".join(sorted(set(t)))
    for m in (4, 8, 16, 64, 256):
        cases = {"present": D.present_pattern(t, m, SEED + m),
                 "absent": D.absent_pattern(t, m, alphabet, SEED + m)}
        for case, p in cases.items():
            if p is None:
                continue
            log(f"novel m={m} {case}")
            measure(t, p, cfg.reps, {"case": case, "sigma_eff": len(alphabet)}, rows)
    # 사람이 실제로 찾을 법한 단어
    for word in ("Emma", "Harriet", "Mr. Knightley", "said she"):
        log(f"novel word {word!r}")
        measure(t, word, cfg.reps, {"case": f"word:{word}",
                                    "sigma_eff": len(alphabet)}, rows)
    save("novel", rows)


def exp_rk_modulus(cfg) -> None:
    """실험 5: 라빈-카프의 법 q를 작게 해 충돌을 늘린다."""
    rows = []
    t = D.random_text(cfg.n_mid, 4, SEED)
    p = D.present_pattern(t, 16, SEED)
    want = A.reference(t, p)
    for q in (97, 10_007, (1 << 31) - 1, A.MERSENNE_61):
        log(f"rk modulus q={q}")
        med, mn, got = timed(A.rabin_karp, t, p, q, reps=cfg.reps)
        res, st = A.rabin_karp_counted(t, p, q=q)
        assert got == want and res == want
        rows.append({"q": q, "n": len(t), "m": len(p), "time_med_s": med,
                     "time_min_s": mn, "hash_hits": st.hash_hits,
                     "false_hits": st.hash_hits - len(want),
                     "comparisons": st.comparisons, "matches": len(want)})
    save("rk_modulus", rows)


def exp_memory(cfg) -> None:
    """실험 6: 추가 메모리(전처리 표 크기, tracemalloc 최대치)와 전처리 시간."""
    rows = []
    t = D.random_text(100_000, 256, SEED)
    prep = {
        "naive": lambda p: None,
        "kmp": A.failure_function,
        "boyer_moore": lambda p: (A.bad_character_table(p), A.good_suffix_table(p)),
        "rabin_karp": lambda p: pow(A.BASE, len(p) - 1, A.MERSENNE_61),
    }
    for m in (4, 16, 64, 256, 1024):
        p = D.present_pattern(t, m, SEED + m)
        for name in ALGOS:
            fast, counted = A.ALGORITHMS[name]
            tracemalloc.start()
            fast(t, p)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            _, st = counted(t, p)
            pmed, _, _ = timed(prep[name], p, reps=cfg.reps)
            rows.append({"algo": name, "n": len(t), "m": m,
                         "peak_bytes": peak, "table_size": st.table_size,
                         "prep_time_med_s": pmed})
        log(f"memory m={m}")
    save("memory", rows)


def exp_loc(cfg) -> None:
    """실험 7: 구현 난이도의 대리 지표. 시간 측정판의 코드 줄 수(빈 줄·주석·문서 제외)."""
    parts = {
        "naive": [A.naive],
        "kmp": [A.kmp, A.failure_function],
        "boyer_moore": [A.boyer_moore, A.bad_character_table,
                        A._suffixes, A.good_suffix_table],
        "rabin_karp": [A.rabin_karp],
    }
    rows = []
    for name, fns in parts.items():
        total = 0
        for fn in fns:
            src = inspect.getsource(fn).splitlines()
            in_doc = False
            for line in src:
                s = line.strip()
                if s.startswith('"""'):
                    if not (s.endswith('"""') and len(s) > 3):
                        in_doc = not in_doc
                    continue
                if in_doc or not s or s.startswith("#"):
                    continue
                total += 1
        rows.append({"algo": name, "functions": len(fns), "lines": total})
    save("loc", rows)


EXPERIMENTS = {
    "growth": exp_growth, "pattern": exp_pattern, "worst": exp_worst,
    "novel": exp_novel, "rk_modulus": exp_rk_modulus, "memory": exp_memory,
    "loc": exp_loc,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="작은 크기로 빠르게")
    ap.add_argument("--only", default="", help="쉼표로 실험 이름 (기본: 전부)")
    ap.add_argument("--reps", type=int, default=None, help="반복 횟수 (기본 7)")
    cfg = ap.parse_args(argv)
    global OUT_DIR
    if cfg.quick:
        OUT_DIR = RESULTS / "quick"
        cfg.ns = [10**3, 10**4, 10**5]
        cfg.ns_worst = [10**3, 10**4]
        cfg.n_mid = 10**5
        cfg.n_worst_m = 10**4
        cfg.reps = cfg.reps or 3
    else:
        cfg.ns = [10**3, 10**4, 10**5, 10**6, 10**7]
        cfg.ns_worst = [10**3, 10**4, 10**5, 10**6]
        cfg.n_mid = 10**6
        cfg.n_worst_m = 10**5
        cfg.reps = cfg.reps or 7
    names = [s for s in cfg.only.split(",") if s] or list(EXPERIMENTS)
    log(f"Python {platform.python_version()} · {platform.platform()} · "
        f"reps={cfg.reps} · 실험={','.join(names)}")
    for name in names:
        EXPERIMENTS[name](cfg)
    log("끝")
    return 0


if __name__ == "__main__":
    sys.exit(main())
