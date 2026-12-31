import unittest
from main import LinkedRoute, Stop, generate_stops, floyd_cycle, merge_sorted
from companion import (fibonacci, subsets, permutations, combination_sum, n_queens,
                       sudoku, word_search, maze_paths, unique_paths, min_path_sum)


class TestRoute(unittest.TestCase):
    def test_modes(self):
        for config in ({}, {"doubly":True}, {"circular":True}):
            with self.subTest(config=config):
                stops = generate_stops(4)
                route = LinkedRoute(stops, **config)
                new = Stop(10, "new")
                route.insert_after(stops[1].stop_id,new)
                self.assertEqual(list(route),stops[:2]+[new]+stops[2:])
                route.remove(stops[0].stop_id)
                self.assertEqual(list(route),[stops[1],new,*stops[2:]])
                route.reverse_iterative()
                self.assertEqual(list(route),[stops[3],stops[2],new,stops[1]])
                if config.get("circular"):
                    self.assertIs(route.tail.next,route.head)
                    self.assertIs(floyd_cycle(route.head),route.head)
                elif config.get("doubly"):
                    self.assertIs(route.tail.previous.previous,route.head.next)
                    self.assertIsNone(route.head.previous)
                else:
                    self.assertIsNone(floyd_cycle(route.head))

    def test_empty_and_tail(self):
        route = LinkedRoute(circular=True)
        self.assertIsNone(route.middle())
        route.append(Stop(0,"a"))
        route.insert_after("a", Stop(1,"b"))
        self.assertEqual(route.remove("b").stop_id,"b")
        self.assertIs(route.tail.next,route.head)
        route.remove("a")
        self.assertEqual(list(route),[])
        with self.assertRaises(KeyError):
            route.remove("unknown")

    def test_reversal_middle_merge(self):
        route = LinkedRoute(generate_stops(4))
        self.assertEqual(route.middle().stop_id,"S0002")
        route.reverse_recursive()
        self.assertEqual(list(route),generate_stops(4)[::-1])
        self.assertEqual([x.eta_min for x in merge_sorted(
            LinkedRoute([Stop(1,"a"),Stop(4,"b")]), LinkedRoute([Stop(2,"c")]))],[1,2,4])

    def test_unintended_cycle(self):
        route=LinkedRoute(generate_stops(5))
        target=route.head.next
        route.tail.next=target
        self.assertIs(floyd_cycle(route.head),target)


class TestCompanion(unittest.TestCase):
    def test_subsets_permutations(self):
        self.assertEqual(len(subsets([1,2,3])),8)
        self.assertEqual(len(permutations([1,2,3])),6)
        self.assertEqual(fibonacci(10),55)
        self.assertEqual(combination_sum([2,3,6,7],7),[[2,2,3],[7]])
        self.assertEqual(len(n_queens(4)),2)

    def test_sudoku(self):
        board=[[int(c) for c in row] for row in ("530070000","600195000","098000060",
                       "800060003","400803001","700020006","060000280","000419005","000080079")]
        solved=sudoku(board)
        self.assertEqual(solved[0],[5,3,4,6,7,8,9,1,2])
        self.assertEqual(board[0][2],0)

    def test_grid(self):
        self.assertTrue(word_search(["AB","CD"],"ABD"))
        self.assertFalse(word_search(["AB","CD"],"ABA"))
        self.assertEqual(len(maze_paths([[1,1],[1,1]])),2)
        self.assertEqual(unique_paths(3,3),6)
        self.assertEqual(min_path_sum([[1,3,1],[1,5,1],[4,2,1]]),7)
