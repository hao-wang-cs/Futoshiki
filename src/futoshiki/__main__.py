"""Run with python -m futoshiki PATH_TO_PUZZLE.json --help."""

import argparse

from .model import load_puzzle
from .solver import CONFIGURATIONS, solve_with_metrics


def main():
    parser = argparse.ArgumentParser(description="Solve and independently validate a Futoshiki puzzle.")
    parser.add_argument('puzzle', help='path to a puzzle JSON file')
    parser.add_argument('--configuration', choices=CONFIGURATIONS, default='BT',
                        help='variable ordering and inference (default: BT)')
    parser.add_argument('--timeout', type=float, default=None, metavar='SECONDS',
                        help='nonnegative search time limit; omitted means unlimited')
    args = parser.parse_args()
    try:
        puzzle = load_puzzle(args.puzzle)
        result = solve_with_metrics(puzzle, args.configuration, args.timeout)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'{puzzle.id}: {result.status} ({result.configuration})')
    print(f'Elapsed seconds: {result.elapsed_seconds:.6f}')
    print(f'Assignments: {result.assignments}')
    print(f'Backtracks: {result.backtracks}')
    if result.grid is not None:
        print('Independent validation passed.')
        for row in result.grid:
            print(' '.join(map(str, row)))
    return {'solved': 0, 'unsatisfiable': 1, 'timeout': 3}[result.status]


if __name__ == '__main__':
    raise SystemExit(main())
