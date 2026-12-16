import json
import unittest
from pathlib import Path


class ExamplePuzzleTest(unittest.TestCase):
    def test_example_is_consistent_with_known_latin_square(self):
        path = Path(__file__).resolve().parents[1] / "data/puzzles/example_5x5.json"
        puzzle = json.loads(path.read_text(encoding="utf-8"))
        n = puzzle["size"]
        grid = [[(r + c) % n + 1 for c in range(n)] for r in range(n)]
        expected = set(range(1, n + 1))
        for row in grid:
            self.assertEqual(set(row), expected)
        for col in zip(*grid):
            self.assertEqual(set(col), expected)
        for given in puzzle["givens"]:
            r, c = given["cell"]
            self.assertEqual(grid[r][c], given["value"])
        for inequality in puzzle["inequalities"]:
            r1, c1 = inequality["less"]
            r2, c2 = inequality["greater"]
            self.assertEqual(abs(r1-r2) + abs(c1-c2), 1)
            self.assertLess(grid[r1][c1], grid[r2][c2])


if __name__ == "__main__":
    unittest.main()
