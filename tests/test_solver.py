import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from futoshiki._vendor.aima.csp import CSP
from futoshiki.model import Puzzle, build_csp, load_puzzle
from futoshiki.solver import ascending_values, solve
from futoshiki.validation import validate_solution

EXAMPLE = Path(__file__).resolve().parents[1] / "data/puzzles/example_5x5.json"


class LoadingTests(unittest.TestCase):
    def load_data(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "puzzle.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return load_puzzle(path)

    def test_load_example(self):
        puzzle = load_puzzle(EXAMPLE)
        self.assertEqual((puzzle.id, puzzle.size), ("example_5x5", 5))
        self.assertEqual(puzzle.givens[0], ((0, 0), 1))
        self.assertEqual(puzzle.inequalities[1], ((1, 4), (0, 4)))

    def test_malformed_fields(self):
        base = json.loads(EXAMPLE.read_text())
        changes = [
            {"size": 0}, {"size": True}, {"size": 2.5}, {"id": ""},
            {"givens": [{"cell": [5, 0], "value": 1}]},
            {"givens": [{"cell": [-1, 0], "value": 1}]},
            {"givens": [{"cell": [True, 0], "value": 1}]},
            {"givens": [{"cell": [0], "value": 1}]},
            {"givens": [{"cell": [0, 0], "value": 6}]},
            {"givens": [{"cell": [0, 0], "value": True}]},
            {"givens": [base["givens"][0]] * 2},
            {"inequalities": [{"less": [0, 0], "greater": [1, 1]}]},
            {"inequalities": [{"less": [0, 0], "greater": [0, 0]}]},
            {"inequalities": [{"less": [0, 0], "greater": [0, 2]}]},
            {"givens": None}, {"givens": {}}, {"inequalities": {}},
            {"inequalities": [{}]},
        ]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.load_data(dict(base, **change))
        for data in ({}, [], None):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.load_data(data)

    def test_invalid_json_and_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            with self.assertRaises(FileNotFoundError):
                load_puzzle(path)
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_puzzle(path)


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.puzzle = load_puzzle(EXAMPLE)
        self.csp = build_csp(self.puzzle)

    def test_variables_domains_and_neighbors(self):
        self.assertIsInstance(self.csp, CSP)
        self.assertEqual(self.csp.variables, [(r, c) for r in range(5) for c in range(5)])
        for cell in self.csp.variables:
            self.assertEqual(self.csp.domains[cell], [dict(self.puzzle.givens)[cell]]
                             if cell in dict(self.puzzle.givens) else [1, 2, 3, 4, 5])
            expected = {other for other in self.csp.variables if other != cell
                        and (other[0] == cell[0] or other[1] == cell[1])}
            self.assertEqual(set(self.csp.neighbors[cell]), expected)

    def test_row_and_column_constraints(self):
        self.assertFalse(self.csp.constraints((2, 0), 2, (2, 4), 2))
        self.assertFalse(self.csp.constraints((0, 2), 3, (4, 2), 3))
        self.assertTrue(self.csp.constraints((2, 0), 2, (2, 4), 3))
        self.assertTrue(self.csp.constraints((0, 0), 2, (1, 1), 2))

    def test_every_inequality_in_both_argument_orders(self):
        for less, greater in self.puzzle.inequalities:
            for a in range(1, 6):
                for b in range(1, 6):
                    with self.subTest(less=less, greater=greater, a=a, b=b):
                        self.assertEqual(self.csp.constraints(less, a, greater, b), a < b)
                        self.assertEqual(self.csp.constraints(greater, b, less, a), a < b)

    def test_fresh_state_and_ascending_restored_values(self):
        self.csp.suppose((0, 1), 3)
        fresh = build_csp(self.puzzle)
        self.assertIsNone(fresh.curr_domains)
        self.assertEqual(fresh.nassigns, 0)
        self.csp.curr_domains[(0, 1)] = [3, 1, 5, 2, 4]
        self.assertEqual(ascending_values((0, 1), {}, self.csp), [1, 2, 3, 4, 5])


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.puzzle = load_puzzle(EXAMPLE)
        self.grid = [[(r + c) % 5 + 1 for c in range(5)] for r in range(5)]

    def test_known_valid_solution(self):
        self.assertTrue(validate_solution(self.puzzle, self.grid))

    def test_bad_shape_values_and_types(self):
        for grid in (None, {}, [], self.grid[:-1], [[1] * 4] * 5,
                     [[0] * 5] * 5, [[6] * 5] * 5, [[True] * 5] * 5,
                     [[1.0] * 5] * 5, [["1"] * 5] * 5):
            with self.subTest(grid=grid):
                self.assertFalse(validate_solution(self.puzzle, grid))

    def test_row_duplicates(self):
        grid = copy.deepcopy(self.grid)
        grid[0][0], grid[1][0] = grid[1][0], grid[0][0]
        self.assertFalse(validate_solution(Puzzle("empty", 5, (), ()), grid))

    def test_column_duplicates_with_valid_rows(self):
        grid = copy.deepcopy(self.grid)
        grid[1] = grid[0][:]
        self.assertFalse(validate_solution(Puzzle("empty", 5, (), ()), grid))

    def test_given_violation_in_otherwise_valid_latin_square(self):
        puzzle = Puzzle("given", 5, (((0, 0), 2),), ())
        self.assertFalse(validate_solution(puzzle, self.grid))

    def test_horizontal_and_vertical_inequality_violations(self):
        for less, greater in (((0, 1), (0, 0)), ((1, 0), (0, 0))):
            puzzle = Puzzle("inequality", 5, (), ((less, greater),))
            self.assertFalse(validate_solution(puzzle, self.grid))


class SolverTests(unittest.TestCase):
    def test_example_solves_and_validates_repeatedly(self):
        puzzle = load_puzzle(EXAMPLE)
        grid = solve(puzzle)
        self.assertTrue(validate_solution(puzzle, grid))
        self.assertEqual(solve(puzzle), grid)

    def test_small_and_fully_prefilled_puzzles(self):
        for puzzle in (Puzzle("single", 1, (), ()), Puzzle("two", 2, (), ()),
                       Puzzle("filled", 2, (((0, 0), 1), ((0, 1), 2),
                                           ((1, 0), 2), ((1, 1), 1)), ())):
            with self.subTest(puzzle=puzzle):
                self.assertTrue(validate_solution(puzzle, solve(puzzle)))

    def test_unsatisfiable_givens(self):
        for givens in ((((0, 0), 1), ((0, 1), 1)), (((0, 0), 2), ((1, 0), 2))):
            self.assertIsNone(solve(Puzzle("unsat", 2, givens, ())))

    def test_unsatisfiable_inequalities_without_givens(self):
        inequalities = (((0, 0), (0, 1)), ((0, 1), (1, 1)),
                        ((1, 1), (1, 0)), ((1, 0), (0, 0)))
        self.assertIsNone(solve(Puzzle("cycle", 2, (), inequalities)))

    def test_opposing_inequalities(self):
        puzzle = Puzzle("opposed", 2, (), (((0, 0), (0, 1)), ((0, 1), (0, 0))))
        self.assertIsNone(solve(puzzle))

    def test_invalid_solver_output_is_rejected_independently(self):
        with patch("futoshiki.solver.backtracking_search", return_value={(0, 0): 2}):
            with self.assertRaises(RuntimeError):
                solve(Puzzle("one", 1, (), ()))
