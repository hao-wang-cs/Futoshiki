"""Seeded clue sampling; no experimental solver configuration is consulted."""

import random

from .model import Puzzle
from .uniqueness import check_uniqueness
from .validation import validate_solution

SIZES = (5, 6, 7)
# Exact counts: givens, inequalities. Frozen after the separate feasibility pilot.
COUNTS = {
    5: {'Easy': (13, 26), 'Medium': (9, 20), 'Hard': (6, 16)},
    6: {'Easy': (18, 39), 'Medium': (13, 30), 'Hard': (9, 24)},
    7: {'Easy': (25, 55), 'Medium': (17, 42), 'Hard': (12, 34)},
}
MAX_NODES = 100000
MAX_ATTEMPTS = 500
BASE_SEED = 452104


def latin_square(size, rng):
    """Shuffle rows, columns and symbols of a cyclic square (not uniform)."""
    rows, cols, symbols = list(range(size)), list(range(size)), list(range(1, size + 1))
    rng.shuffle(rows)
    rng.shuffle(cols)
    rng.shuffle(symbols)
    return tuple(tuple(symbols[(r + c) % size] for c in cols) for r in rows)


def sample_candidate(size, given_count, inequality_count, seed, puzzle_id='candidate'):
    """Sample exact clue counts without replacement from a seeded Latin square."""
    if type(size) is not int or size not in SIZES:
        raise ValueError('size must be 5, 6, or 7')
    if (type(given_count) is not int or not 0 <= given_count <= size * size
            or type(inequality_count) is not int
            or not 0 <= inequality_count <= 2 * size * (size - 1)):
        raise ValueError('invalid clue counts')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    rng = random.Random(seed)
    grid = latin_square(size, rng)
    cells = [(r, c) for r in range(size) for c in range(size)]
    edges = [(a, (a[0] + dr, a[1] + dc)) for a in cells
             for dr, dc in ((0, 1), (1, 0))
             if a[0] + dr < size and a[1] + dc < size]
    givens = tuple((a, grid[a[0]][a[1]]) for a in sorted(rng.sample(cells, given_count)))
    inequalities = []
    for a, b in rng.sample(edges, inequality_count):
        inequalities.append((a, b) if grid[a[0]][a[1]] < grid[b[0]][b[1]] else (b, a))
    puzzle = Puzzle(puzzle_id, size, givens, tuple(sorted(inequalities)))
    if not validate_solution(puzzle, grid):
        raise RuntimeError('generated invalid source solution')
    return puzzle, grid


def fingerprint(puzzle):
    """Canonical exact-instance identity, ignoring ID and clue array ordering."""
    return (puzzle.size, tuple(sorted(puzzle.givens)), tuple(sorted(set(puzzle.inequalities))))


def slot_seed(size, difficulty, index):
    return BASE_SEED + size * 1000000 + tuple(COUNTS[size]).index(difficulty) * 100000 + index * 1000


def generate_puzzle(size, difficulty, index, seen=None, max_attempts=MAX_ATTEMPTS,
                    max_nodes=MAX_NODES):
    """First unique nonduplicate candidate in a fixed per-slot seed interval.

    Limits cause explicit rejection/failure, never a weaker uniqueness claim or
    a change of clue counts. Caller owns the optional set of accepted identities.
    """
    if size not in SIZES or difficulty not in COUNTS[size]:
        raise ValueError('unknown size or difficulty')
    if type(index) is not int or not 1 <= index <= 5:
        raise ValueError('index must be 1 through 5')
    if type(max_attempts) is not int or not 0 <= max_attempts <= MAX_ATTEMPTS:
        raise ValueError('max_attempts must be between 0 and 500')
    start = slot_seed(size, difficulty, index)
    puzzle_id = f'futo-{size}-{difficulty.lower()}-{index:02d}'
    rejected = {'multiple': 0, 'limit': 0, 'duplicate': 0}
    for attempt in range(max_attempts):
        seed = start + attempt
        puzzle, grid = sample_candidate(size, *COUNTS[size][difficulty], seed, puzzle_id)
        identity = fingerprint(puzzle)
        if seen is not None and identity in seen:
            rejected['duplicate'] += 1
            continue
        result = check_uniqueness(puzzle, max_nodes)
        if result.status == 'unsatisfiable':
            raise RuntimeError('candidate contradicts its source solution')
        if result.status != 'unique':
            rejected[result.status] += 1
            continue
        if result.solutions != (grid,):
            raise RuntimeError('unique solution differs from source')
        if seen is not None:
            seen.add(identity)
        return puzzle, grid, seed, attempt + 1, result.nodes, rejected
    raise RuntimeError(f'{puzzle_id}: no accepted puzzle in {max_attempts} attempts')


def puzzle_data(puzzle):
    return {'id': puzzle.id, 'size': puzzle.size,
            'givens': [{'cell': list(a), 'value': v} for a, v in puzzle.givens],
            'inequalities': [{'less': list(a), 'greater': list(b)} for a, b in puzzle.inequalities]}
