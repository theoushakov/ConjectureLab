import itertools
import unittest
from conjecturelab import Graph, GraphSpace, BinaryMatrix, BinaryMatrixSpace, search, Status


class GraphTests(unittest.TestCase):
    def test_counts(self):
        for n, count in [(1, 1), (2, 2), (3, 4), (4, 11), (5, 34)]:
            self.assertEqual(sum(1 for _ in GraphSpace(n).objects()), 2 ** (n * (n - 1) // 2))
            self.assertEqual(sum(1 for _ in GraphSpace(n, up_to_isomorphism=True).objects()), count)
        self.assertEqual(sum(1 for _ in GraphSpace(4, connected=True, up_to_isomorphism=True).objects()), 6)

    def test_relabeling(self):
        g = Graph.from_edges(5, [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)])
        for p in itertools.permutations(range(5)):
            self.assertEqual(g.canonical_key(),
                             Graph.from_edges(5, [(p[u], p[v]) for u, v in g.edges()]).canonical_key())

    def test_chromatic_independent(self):
        for g in GraphSpace(4).objects():
            expected = next(k for k in range(1, g.n + 1)
                            if any(all(c[u] != c[v] for u, v in g.edges())
                                   for c in itertools.product(range(k), repeat=g.n)))
            self.assertEqual(g.chromatic_number(), expected)


class MatrixTests(unittest.TestCase):
    def test_counts_and_symmetry(self):
        self.assertEqual(len(list(BinaryMatrixSpace(2, 3).objects())), 64)
        self.assertEqual(len(list(BinaryMatrixSpace(2, 2, up_to_permutation=True).objects())), 7)
        a = BinaryMatrix.from_rows([[1, 0, 0], [1, 1, 0]])
        v = a.values()
        for p in itertools.permutations(range(2)):
            for q in itertools.permutations(range(3)):
                b = BinaryMatrix.from_rows([[v[i][j] for j in q] for i in p])
                self.assertEqual(a.canonical_key(), b.canonical_key())
        self.assertEqual(a.transpose().transpose(), a)

    def test_matching_independent(self):
        for a in BinaryMatrixSpace(3, 3).objects():
            v = a.values()
            expected = max(sum(v[i][j] for i, j in enumerate(p)) for p in itertools.permutations(range(3)))
            self.assertEqual(a.matching_size(), expected)

    def test_search_matching(self):
        r = search(BinaryMatrixSpace(3, 3, up_to_permutation=True),
                   lambda a: a.matching_size() == a.rows,
                   admissible=lambda a: a.rows == a.cols and min(*a.row_sums(), *a.col_sums()) > 0)
        self.assertEqual(r.status, Status.FOUND)
        self.assertEqual(r.counterexample.rows, 3)
        self.assertEqual(r.counterexample.matching_size(), 2)

    def test_invalid(self):
        for x in ([], [[1], [1, 0]], [[2]]):
            with self.assertRaises(ValueError):
                BinaryMatrix.from_rows(x)
