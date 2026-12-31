import unittest
from main import DisjointSet, Link, kruskal, prim, cycle_count, synthetic_links


class NetworkTests(unittest.TestCase):
    def test_union_strategies(self):
        for strategy in ("size", "rank"):
            dsu = DisjointSet(6, strategy)
            self.assertTrue(dsu.union(1, 2))
            self.assertTrue(dsu.union(3, 4))
            self.assertTrue(dsu.union(1, 4))
            self.assertFalse(dsu.union(2, 3))
            self.assertEqual(dsu.find(4), dsu.find(2))
            self.assertEqual(dsu.components, 3)

    def test_known_tree(self):
        edges = [Link(1, 0, 1), Link(4, 0, 2), Link(2, 1, 2), Link(5, 2, 3)]
        for method in (kruskal, prim):
            tree, cost, components = method(4, edges)
            self.assertEqual((len(tree), cost, components), (3, 8, 1))
        self.assertEqual(cycle_count(4, edges), (1, 1))

    def test_disconnected_and_empty(self):
        for method in (kruskal, prim):
            self.assertEqual(method(4, [Link(2, 0, 1)])[1:], (2, 3))
            self.assertEqual(method(0, []), ([], 0, 0))

    def test_bad_link(self):
        with self.assertRaises(ValueError):
            kruskal(2, [Link(1, 1, 2)])

    def test_random_crosscheck(self):
        for n in range(1, 30):
            edges = synthetic_links(n, 30)
            self.assertEqual(kruskal(n, edges)[1:], prim(n, edges)[1:])


if __name__ == "__main__":
    unittest.main()
