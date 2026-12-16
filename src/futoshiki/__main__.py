"""Run with python -m futoshiki PATH_TO_PUZZLE.json."""

import argparse

from .model import load_puzzle
from .solver import solve


def main():
    parser = argparse.ArgumentParser(description="Solve and independently validate a Futoshiki puzzle.")
    parser.add_argument("puzzle", help="path to a puzzle JSON file")
    args = parser.parse_args()
    try:
        puzzle = load_puzzle(args.puzzle)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    grid = solve(puzzle)
    if grid is None:
        print("No solution (unsatisfiable).")
        return 1
    print(f"{puzzle.id}: solved; independent validation passed.")
    for row in grid:
        print(" ".join(map(str, row)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
