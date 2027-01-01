import itertools
import random
import unittest
from conjecturelab import BallDistribution, BallSolution, BallSpace, search, solve_balls, Status
from conjecturelab._backend import exact_cover, exact_cover_python


def brute_balls(a):
    """Independent literal enumeration of involutions on labelled balls."""
    tokens = a.tokens()
    def involutions(remaining, swaps):
        if not remaining:
            yield swaps
            return
        u, *tail = remaining
        yield from involutions(tail, swaps)
        for i, v in enumerate(tail):
            if tokens[u][0] != tokens[v][0]:
                yield from involutions(tail[:i] + tail[i+1:], (*swaps, (u, v)))
    return any(BallSolution(s).verify(a) for s in involutions(list(range(len(tokens))), ()))


class BallsTests(unittest.TestCase):
    def test_validation(self):
        for a in ((), ((2, 0), (2, 0)), ((1, 1), (0, 1))):
            with self.assertRaises(ValueError):
                BallDistribution(a)

    def test_balanced_generation(self):
        got = list(BallSpace(3, 3).objects())
        self.assertEqual(len(got), 55)
        self.assertEqual(len(set(got)), 55)
        expected = set()
        for flat in itertools.product(range(4), repeat=9):
            rows = tuple(tuple(flat[i:i+3]) for i in range(0, 9, 3))
            if all(sum(r) == 3 for r in rows) and all(sum(c) == 3 for c in zip(*rows)):
                expected.add(BallDistribution(rows))
        self.assertEqual(set(got), expected)

    def test_exact_swaps_against_involutions(self):
        for n, k in ((1, 3), (2, 3), (3, 2), (3, 3)):
            for a in BallSpace(n, k).objects():
                sol = solve_balls(a)
                self.assertEqual(sol is not None, brute_balls(a), a)
                if sol is not None:
                    self.assertTrue(sol.verify(a))

    def test_symmetry_search(self):
        for a in BallSpace(3, 3).objects():
            b = BallDistribution(tuple(tuple(reversed(r)) for r in reversed(a.counts)))
            self.assertEqual(a.canonical_key(), b.canonical_key())
        reps = list(BallSpace(3, 3, up_to_permutation=True).objects())
        self.assertEqual(len(reps), 5)
        r = search(BallSpace(3, 3), lambda a: solve_balls(a) is not None)
        self.assertEqual((r.status, r.checked), (Status.EXHAUSTED, 55))

    def test_witness(self):
        a = BallDistribution(((2, 0), (0, 2)))
        self.assertFalse(BallSolution(()).verify(a))
        self.assertFalse(BallSolution(((0, 2), (0, 3))).verify(a))
        self.assertTrue(solve_balls(a).verify(a))


class BackendTests(unittest.TestCase):
    def test_against_brute_cover(self):
        rng = random.Random(42)
        for n in range(1, 7):
            for _ in range(30):
                rows = [rng.randrange(1, 1 << n) for _ in range(7)]
                def valid(indices):
                    union = 0
                    for i in indices:
                        if union & rows[i]:
                            return False
                        union |= rows[i]
                    return union == (1 << n) - 1
                expected = any(valid(i for i in range(len(rows)) if mask >> i & 1)
                               for mask in range(1 << len(rows)))
                for solve in (exact_cover, exact_cover_python):
                    result = solve(n, rows)
                    self.assertEqual(result is not None, expected)
                    if result is not None:
                        self.assertTrue(valid(result))
        self.assertEqual(exact_cover(0, []), [])
        self.assertEqual(exact_cover(65, [(1 << 65) - 1]), [0])
