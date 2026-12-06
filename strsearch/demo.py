"""한 번에 보는 비교표. 소설 Emma에서 단어를 찾고, 네 방식을 나란히 잰다.

    python -m strsearch.demo                 # 기본 단어 "Mr. Knightley"
    python -m strsearch.demo "Harriet"       # 원하는 단어
"""

import sys
import time

from . import algorithms as A
from . import datagen as D


def width(s: str) -> int:
    """터미널에서 차지하는 칸 수 (한글은 2칸)."""
    return sum(2 if ord(c) >= 0x1100 else 1 for c in s)


def cell(s, w: int, left: bool = False) -> str:
    s = str(s)
    gap = " " * max(0, w - width(s))
    return s + gap if left else gap + s


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    word = argv[0] if argv else "Mr. Knightley"
    text = D.novel_text()
    want = A.reference(text, word)
    print(f"=== 부분 문자열 검색 비교: 소설 Emma ({len(text):,} 글자) ===")
    print(f"패턴 {word!r} (m = {len(word)}) · 정답 {len(want)}곳 · "
          f"처음 위치 {want[:3]}{' …' if len(want) > 3 else ''}\n")
    cols = (16, 10, 12, 8, 8, 6)
    head = ("방식", "시간(ms)", "비교 횟수", "글자당", "찾은 수", "정답")
    print(cell(head[0], cols[0], left=True)
          + "".join(cell(h, w) for h, w in zip(head[1:], cols[1:])))
    print("-" * sum(cols))
    for name, (fast, counted) in A.ALGORITHMS.items():
        best = float("inf")
        for _ in range(5):
            t0 = time.perf_counter()
            got = fast(text, word)
            best = min(best, time.perf_counter() - t0)
        _, st = counted(text, word)
        vals = (f"{best * 1e3:.2f}", f"{st.comparisons:,}",
                f"{st.comparisons / len(text):.3f}", len(got),
                "yes" if got == want else "NO")
        print(cell(A.LABELS[name], cols[0], left=True)
              + "".join(cell(v, w) for v, w in zip(vals, cols[1:])))
    best = float("inf")
    for _ in range(5):
        t0 = time.perf_counter()
        A.reference(text, word)
        best = min(best, time.perf_counter() - t0)
    vals = (f"{best * 1e3:.2f}", "-", "-", len(want), "-")
    print(cell(A.LABELS["str_find"], cols[0], left=True)
          + "".join(cell(v, w) for v, w in zip(vals, cols[1:])))
    print("\n시간 = 5회 중 최솟값. 비교 횟수 = 검색 단계의 글자 비교 (전처리 제외).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
