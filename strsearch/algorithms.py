"""부분 문자열 검색 네 가지: 단순 비교, KMP, 보이어-무어, 라빈-카프.

모든 함수는 텍스트 t에서 패턴 p가 나타나는 **모든 시작 위치**(겹침 포함, 0부터)를
오름차순 리스트로 돌려준다. 라이브러리는 쓰지 않는다.

각 방식마다 두 벌이 있다.

- ``<이름>(t, p)``: 시간 측정용. 계수기가 없어 측정에 군더더기가 없다.
- ``<이름>_counted(t, p)``: 횟수 측정용. 결과 위치와 Stats를 함께 돌려준다.
  두 벌은 같은 논리이며, tests/test_algorithms.py가 둘의 결과가 같음을 확인한다.

비교 횟수(Stats.comparisons)의 정의: **검색 단계에서** 텍스트 글자 하나와 패턴
글자 하나를 비교한 횟수. 전처리(실패 함수, 이동 표, 패턴 해시)는 넣지 않는다.
네 방식에 같은 정의를 쓰기 위해서다.
"""

from __future__ import annotations

from dataclasses import dataclass

MERSENNE_61 = (1 << 61) - 1  # 라빈-카프 기본 법(소수)
BASE = 256                   # 라빈-카프 기수


@dataclass
class Stats:
    comparisons: int = 0   # 검색 단계의 글자 비교 횟수
    windows: int = 0       # 패턴을 맞대 본 위치(창)의 수
    hash_hits: int = 0     # 라빈-카프: 해시가 같아 글자 확인을 한 창의 수
    table_size: int = 0    # 전처리 표의 원소 수 (추가 메모리의 근사)


# ---------------------------------------------------------------------------
# 1. 단순 비교 (brute force)
# ---------------------------------------------------------------------------

def naive(t: str, p: str) -> list[int]:
    n, m = len(t), len(p)
    out = []
    for i in range(n - m + 1):
        j = 0
        while j < m and t[i + j] == p[j]:
            j += 1
        if j == m:
            out.append(i)
    return out


def naive_counted(t: str, p: str) -> tuple[list[int], Stats]:
    n, m = len(t), len(p)
    st = Stats()
    out = []
    for i in range(n - m + 1):
        st.windows += 1
        j = 0
        while j < m:
            st.comparisons += 1
            if t[i + j] != p[j]:
                break
            j += 1
        if j == m:
            out.append(i)
    return out, st


# ---------------------------------------------------------------------------
# 2. KMP (Knuth-Morris-Pratt)
# ---------------------------------------------------------------------------

def failure_function(p: str) -> list[int]:
    """f[i] = p[0..i]의 진접두사이면서 접미사인 가장 긴 문자열의 길이."""
    m = len(p)
    f = [0] * m
    k = 0
    for i in range(1, m):
        while k and p[i] != p[k]:
            k = f[k - 1]
        if p[i] == p[k]:
            k += 1
        f[i] = k
    return f


def kmp(t: str, p: str) -> list[int]:
    m = len(p)
    if m == 0 or m > len(t):
        return []
    f = failure_function(p)
    out = []
    q = 0
    for i, ch in enumerate(t):
        while q and ch != p[q]:
            q = f[q - 1]
        if ch == p[q]:
            q += 1
            if q == m:
                out.append(i - m + 1)
                q = f[q - 1]
    return out


def kmp_counted(t: str, p: str) -> tuple[list[int], Stats]:
    m = len(p)
    st = Stats()
    if m == 0 or m > len(t):
        return [], st
    f = failure_function(p)
    st.table_size = m
    out = []
    q = 0
    for i, ch in enumerate(t):
        while True:
            st.comparisons += 1
            if ch == p[q]:
                q += 1
                break
            if q == 0:
                break
            q = f[q - 1]
        if q == m:
            out.append(i - m + 1)
            q = f[q - 1]
    return out, st


# ---------------------------------------------------------------------------
# 3. 보이어-무어 (나쁜 문자 규칙 + 강한 좋은 접미사 규칙)
#    이동 표 계산은 Charras & Lecroq, "Handbook of Exact String Matching
#    Algorithms"(2004)의 BM 의사코드를 Python으로 옮긴 것이다.
# ---------------------------------------------------------------------------

def bad_character_table(p: str) -> dict[str, int]:
    """글자 -> 패턴에서 마지막으로 나타난 위치. 없는 글자는 -1로 취급."""
    return {ch: i for i, ch in enumerate(p)}


def _suffixes(p: str) -> list[int]:
    m = len(p)
    suff = [0] * m
    suff[m - 1] = m
    g = m - 1
    f = 0
    for i in range(m - 2, -1, -1):
        if i > g and suff[i + m - 1 - f] < i - g:
            suff[i] = suff[i + m - 1 - f]
        else:
            if i < g:
                g = i
            f = i
            while g >= 0 and p[g] == p[g + m - 1 - f]:
                g -= 1
            suff[i] = f - g
    return suff


def good_suffix_table(p: str) -> list[int]:
    """gs[j] = p[j]에서 틀렸을 때 좋은 접미사 규칙이 허락하는 이동 거리."""
    m = len(p)
    suff = _suffixes(p)
    gs = [m] * m
    j = 0
    for i in range(m - 1, -1, -1):
        if suff[i] == i + 1:
            while j < m - 1 - i:
                if gs[j] == m:
                    gs[j] = m - 1 - i
                j += 1
    for i in range(m - 1):
        gs[m - 1 - suff[i]] = m - 1 - i
    return gs


def boyer_moore(t: str, p: str) -> list[int]:
    n, m = len(t), len(p)
    if m == 0 or m > n:
        return []
    last = bad_character_table(p)
    gs = good_suffix_table(p)
    out = []
    s = 0
    while s <= n - m:
        j = m - 1
        while j >= 0 and p[j] == t[s + j]:
            j -= 1
        if j < 0:
            out.append(s)
            s += gs[0]
        else:
            bc = j - last.get(t[s + j], -1)
            s += gs[j] if gs[j] > bc else bc
    return out


def boyer_moore_counted(t: str, p: str) -> tuple[list[int], Stats]:
    n, m = len(t), len(p)
    st = Stats()
    if m == 0 or m > n:
        return [], st
    last = bad_character_table(p)
    gs = good_suffix_table(p)
    st.table_size = len(last) + m
    out = []
    s = 0
    while s <= n - m:
        st.windows += 1
        j = m - 1
        while j >= 0:
            st.comparisons += 1
            if p[j] != t[s + j]:
                break
            j -= 1
        if j < 0:
            out.append(s)
            s += gs[0]
        else:
            bc = j - last.get(t[s + j], -1)
            s += gs[j] if gs[j] > bc else bc
    return out, st


# ---------------------------------------------------------------------------
# 4. 라빈-카프 (굴리는 다항식 해시, 해시가 같으면 글자로 확인)
# ---------------------------------------------------------------------------

def rabin_karp(t: str, p: str, q: int = MERSENNE_61, b: int = BASE) -> list[int]:
    n, m = len(t), len(p)
    if m == 0 or m > n:
        return []
    h = pow(b, m - 1, q)
    hp = ht = 0
    for i in range(m):
        hp = (hp * b + ord(p[i])) % q
        ht = (ht * b + ord(t[i])) % q
    out = []
    last = n - m
    for s in range(last + 1):
        if hp == ht:
            # 확인도 다른 방식처럼 Python에서 한 글자씩 한다.
            # (t[s:s+m] == p 로 쓰면 C 수준 비교라서 조건이 달라진다.)
            k = 0
            while k < m and t[s + k] == p[k]:
                k += 1
            if k == m:
                out.append(s)
        if s < last:
            ht = ((ht - ord(t[s]) * h) * b + ord(t[s + m])) % q
    return out


def rabin_karp_counted(t: str, p: str, q: int = MERSENNE_61,
                       b: int = BASE) -> tuple[list[int], Stats]:
    n, m = len(t), len(p)
    st = Stats()
    if m == 0 or m > n:
        return [], st
    h = pow(b, m - 1, q)
    hp = ht = 0
    for i in range(m):
        hp = (hp * b + ord(p[i])) % q
        ht = (ht * b + ord(t[i])) % q
    out = []
    last = n - m
    for s in range(last + 1):
        st.windows += 1
        if hp == ht:
            st.hash_hits += 1
            k = 0
            while k < m:
                st.comparisons += 1
                if t[s + k] != p[k]:
                    break
                k += 1
            if k == m:
                out.append(s)
        if s < last:
            ht = ((ht - ord(t[s]) * h) * b + ord(t[s + m])) % q
    return out, st


# ---------------------------------------------------------------------------
# 목록: 부르는 쪽은 이 표만 훑는다.
# ---------------------------------------------------------------------------

ALGORITHMS = {
    "naive": (naive, naive_counted),
    "kmp": (kmp, kmp_counted),
    "boyer_moore": (boyer_moore, boyer_moore_counted),
    "rabin_karp": (rabin_karp, rabin_karp_counted),
}

LABELS = {
    "naive": "단순 비교",
    "kmp": "KMP",
    "boyer_moore": "보이어-무어",
    "rabin_karp": "라빈-카프",
    "str_find": "str.find (참고)",
}


def reference(t: str, p: str) -> list[int]:
    """정답: 내장 str.find를 한 칸씩 옮겨 가며 부른다 (겹침 포함)."""
    out = []
    i = t.find(p)
    while i != -1:
        out.append(i)
        i = t.find(p, i + 1)
    return out
