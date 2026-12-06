"""실험 입력을 만든다. 같은 seed면 언제 어디서 돌려도 같은 입력이 나온다."""

from __future__ import annotations

import random
from pathlib import Path

ALPHABETS = {
    2: "ab",
    4: "ACGT",
    26: "abcdefghijklmnopqrstuvwxyz",
    256: "".join(chr(c) for c in range(256)),
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
NOVEL_PATH = DATA_DIR / "austen-emma.txt"


def random_text(n: int, sigma: int, seed: int) -> str:
    rng = random.Random(seed)
    return "".join(rng.choices(ALPHABETS[sigma], k=n))


def present_pattern(t: str, m: int, seed: int) -> str:
    """텍스트 안에서 무작위 위치의 길이 m 조각을 뽑는다 (반드시 '있음')."""
    rng = random.Random(seed)
    s = rng.randrange(len(t) - m + 1)
    return t[s:s + m]


def absent_pattern(t: str, m: int, alphabet: str, seed: int,
                   tries: int = 200) -> str | None:
    """같은 알파벳으로 만든 무작위 패턴 중 텍스트에 없는 것을 고른다.

    알파벳과 m이 작으면(예: σ=2, m=4 → 16가지) 모든 패턴이 텍스트에 나타나
    '없음' 패턴을 만들 수 없다. 그때는 None을 돌려주고 실험에서 뺀다.
    """
    rng = random.Random(seed)
    for _ in range(tries):
        p = "".join(rng.choices(alphabet, k=m))
        if p not in t:
            return p
    return None


def worst_mismatch(n: int, m: int) -> tuple[str, str]:
    """aⁿ에서 aᵐ⁻¹b 찾기: 단순 비교의 최악 (매 위치에서 m번 비교 후 실패)."""
    return "a" * n, "a" * (m - 1) + "b"


def worst_all_match(n: int, m: int) -> tuple[str, str]:
    """aⁿ에서 aᵐ 찾기: 모든 위치가 매치. 보이어-무어·라빈-카프의 최악."""
    return "a" * n, "a" * m


def novel_text() -> str:
    if not NOVEL_PATH.exists():
        raise FileNotFoundError(
            f"{NOVEL_PATH} 가 없습니다. 'python tools/get_novel.py'로 받으세요.")
    return NOVEL_PATH.read_text(encoding="utf-8")
