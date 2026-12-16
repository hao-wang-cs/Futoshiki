"""Independent bounded enumeration, separate from measured AIMA search."""

from dataclasses import dataclass

from .validation import validate_solution


@dataclass(frozen=True)
class UniquenessResult:
    status: str  # unique, multiple, unsatisfiable, or limit
    solutions: tuple
    nodes: int


def check_uniqueness(puzzle, max_nodes=100000):
    """Stop at two solutions; only exhaustive one-solution search is unique.

    A deterministic recursive-entry budget makes acceptance reproducible. Uses
    direct row/column sets and inequalities, never AIMA or build_csp. A limit
    result never certifies uniqueness, even when one solution has been found.
    """
    if type(max_nodes) is not int or max_nodes < 0:
        raise ValueError('max_nodes must be a nonnegative integer')
    n = puzzle.size
    grid = [[0] * n for _ in range(n)]
    rows = [set() for _ in range(n)]
    cols = [set() for _ in range(n)]
    givens = dict(puzzle.givens)
    links = {(r, c): [] for r in range(n) for c in range(n)}
    for a, b in puzzle.inequalities:
        links[a].append((b, True))
        links[b].append((a, False))
    solutions = []
    nodes = 0

    def choices(r, c):
        values = [givens[r, c]] if (r, c) in givens else range(1, n + 1)
        return [v for v in values if v not in rows[r] and v not in cols[c]
                and all(not grid[b[0]][b[1]] or
                        (v < grid[b[0]][b[1]] if less else v > grid[b[0]][b[1]])
                        for b, less in links[r, c])]

    def visit():
        nonlocal nodes
        if nodes >= max_nodes:
            raise OverflowError
        nodes += 1
        best = None
        for r in range(n):
            for c in range(n):
                if grid[r][c] == 0:
                    values = choices(r, c)
                    if not values:
                        return
                    if best is None or len(values) < len(best[2]):
                        best = (r, c, values)
        if best is None:
            solution = tuple(tuple(row) for row in grid)
            if not validate_solution(puzzle, solution):
                raise RuntimeError('enumerator returned invalid solution')
            solutions.append(solution)
            return
        r, c, values = best
        for v in values:
            grid[r][c] = v
            rows[r].add(v)
            cols[c].add(v)
            visit()
            rows[r].remove(v)
            cols[c].remove(v)
            grid[r][c] = 0
            if len(solutions) == 2:
                return

    try:
        visit()
    except OverflowError:
        return UniquenessResult('limit', tuple(solutions), nodes)
    status = 'multiple' if len(solutions) == 2 else 'unique' if solutions else 'unsatisfiable'
    return UniquenessResult(status, tuple(solutions), nodes)
