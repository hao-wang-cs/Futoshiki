"""Check complete grids directly, independently of AIMA and the CSP model."""


def validate_solution(puzzle, grid):
    """Return whether a list/tuple of rows satisfies every puzzle constraint."""
    n = puzzle.size
    if not isinstance(grid, (list, tuple)) or len(grid) != n:
        return False
    if any(not isinstance(row, (list, tuple)) or len(row) != n for row in grid):
        return False
    if any(type(value) is not int or not 1 <= value <= n for row in grid for value in row):
        return False
    expected = set(range(1, n + 1))
    if any(set(row) != expected for row in grid):
        return False
    if any({grid[r][c] for r in range(n)} != expected for c in range(n)):
        return False
    if any(grid[r][c] != value for (r, c), value in puzzle.givens):
        return False
    return all(grid[a[0]][a[1]] < grid[b[0]][b[1]] for a, b in puzzle.inequalities)
