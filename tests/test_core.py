import unittest
from conjecturelab import Graph, GraphSpace, Status, search, minimize


class CoreTests(unittest.TestCase):
    def test_budget_and_exhaustion(self):
        space = GraphSpace(3)
        self.assertEqual(search(space, lambda _: True).status, Status.EXHAUSTED)
        r = search(space, lambda _: True, max_objects=3)
        self.assertEqual((r.status, r.examined, r.checked), (Status.BUDGET, 3, 3))
        self.assertEqual(search(space, lambda _: True, max_objects=8).status, Status.EXHAUSTED)
        self.assertEqual(search(space, lambda _: False, max_objects=0).status, Status.BUDGET)

    def test_filter_and_minimization(self):
        space = GraphSpace(5, connected=True)
        r = search(space, lambda g: g.chromatic_number() <= 2,
                   admissible=lambda g: g.triangle_free())
        self.assertEqual(r.status, Status.FOUND)
        self.assertEqual(r.counterexample.n, 5)
        self.assertEqual(r.counterexample.degrees(), (2,) * 5)
        self.assertTrue(r.counterexample.connected())
        self.assertGreater(r.reduction_checks, 0)
        g = Graph.from_edges(5, [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)])
        small, _ = minimize(space, g, lambda h: h.chromatic_number() <= 2)
        self.assertEqual((small.n, small.mask.bit_count()), (3, 3))
        self.assertTrue(small.connected())

    def test_no_minimization(self):
        r = search(GraphSpace(3), lambda _: False, minimize_result=False)
        self.assertEqual(r.original, r.counterexample)
        self.assertEqual(r.reduction_checks, 0)

    def test_errors(self):
        with self.assertRaises(ValueError):
            search(GraphSpace(2), lambda _: True, max_objects=-1)
        with self.assertRaises(ValueError):
            minimize(GraphSpace(2), Graph(2), lambda _: True)
        with self.assertRaises(ZeroDivisionError):
            search(GraphSpace(2), lambda _: 1 / 0)
