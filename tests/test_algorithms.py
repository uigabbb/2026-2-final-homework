"""정확성 검사: 네 방식 x 두 벌(시간용·횟수용)을 정답(str.find)과 대조한다.

실행: python -m unittest -v   (저장소 맨 위 폴더에서)
"""

import itertools
import random
import unittest

from strsearch.algorithms import (ALGORITHMS, failure_function,
                                  rabin_karp, rabin_karp_counted, reference)
from strsearch import datagen


def all_versions():
    for name, (fast, counted) in ALGORITHMS.items():
        yield f"{name}", fast
        yield f"{name}_counted", lambda t, p, c=counted: c(t, p)[0]


class TestCorrectness(unittest.TestCase):

    def check(self, t, p):
        want = reference(t, p)
        for label, fn in all_versions():
            with self.subTest(algo=label, t=t[:40], p=p[:40]):
                self.assertEqual(fn(t, p), want)

    def test_examples(self):
        cases = [
            ("ACACAGACA", "ACA"),          # 보고서 예시, 겹침 포함 [0, 2, 6]
            ("aaaaa", "aa"),               # 모두 겹침
            ("abc", "abc"),                # 텍스트 = 패턴
            ("abc", "abcd"),               # 패턴이 더 김
            ("abc", "x"),                  # 없음
            ("abababab", "abab"),
            ("", "a"),
            ("a", "a"),
        ]
        for t, p in cases:
            self.check(t, p)
        self.assertEqual(reference("ACACAGACA", "ACA"), [0, 2, 6])

    def test_random_small_alphabets(self):
        rng = random.Random(7)
        for _ in range(3000):
            alpha = rng.choice(["ab", "abc", "ACGT"])
            t = "".join(rng.choices(alpha, k=rng.randint(0, 80)))
            p = "".join(rng.choices(alpha, k=rng.randint(1, 8)))
            self.check(t, p)

    def test_every_short_binary_pattern(self):
        # 길이 1~5의 모든 이진 패턴 x 여러 텍스트: 이동 표의 구석을 다 밟는다.
        texts = ["abaababaabaab" * 3, "aaaaabbbbbababab", "b" * 20 + "a"]
        for m in range(1, 6):
            for tup in itertools.product("ab", repeat=m):
                for t in texts:
                    self.check(t, "".join(tup))

    def test_worst_cases(self):
        for m in (1, 2, 16, 64):
            self.check(*datagen.worst_mismatch(500, m))
            self.check(*datagen.worst_all_match(500, m))

    def test_large_alphabet_and_novel_text(self):
        t = datagen.random_text(5000, 256, seed=1)
        for m in (1, 4, 16, 64):
            self.check(t, datagen.present_pattern(t, m, seed=m))
        novel = datagen.novel_text()[:20000]
        for p in ("the", "Emma", "Mr. Knightley", "would not"):
            self.check(novel, p)


class TestDetails(unittest.TestCase):

    def test_failure_function_example(self):
        self.assertEqual(failure_function("ABABC"), [0, 0, 1, 2, 0])
        self.assertEqual(failure_function("AAAA"), [0, 1, 2, 3])

    def test_rabin_karp_small_modulus_still_correct(self):
        # 법을 작게 하면 충돌이 늘지만, 글자 확인 덕분에 답은 그대로다.
        t = datagen.random_text(3000, 4, seed=3)
        p = datagen.present_pattern(t, 12, seed=4)
        for q in (2, 7, 101, 1009):
            self.assertEqual(rabin_karp(t, p, q=q), reference(t, p))
            res, st = rabin_karp_counted(t, p, q=q)
            self.assertEqual(res, reference(t, p))
            self.assertGreaterEqual(st.hash_hits, len(res))

    def test_counts_match_theory_on_worst_input(self):
        n, m = 1000, 8
        t, p = datagen.worst_mismatch(n, m)
        _, st = ALGORITHMS["naive"][1](t, p)
        self.assertEqual(st.comparisons, (n - m + 1) * m)   # 정확히 (n-m+1)m
        _, st = ALGORITHMS["kmp"][1](t, p)
        self.assertLessEqual(st.comparisons, 2 * n)          # KMP 상한 2n


if __name__ == "__main__":
    unittest.main()
