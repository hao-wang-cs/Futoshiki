"""Baseline backtracking solver using the vendored AIMA implementation."""

from ._vendor.aima.csp import backtracking_search, first_unassigned_variable, no_inference
from .model import build_csp
from .validation import validate_solution


def ascending_values(var, assignment, csp):
    """Keep value ordering fixed even after AIMA restores a domain."""
    return sorted(csp.choices(var))


def solve(puzzle):
    """Return a validated grid, or None if exhaustive search finds no solution."""
    csp = build_csp(puzzle)
    assignment = backtracking_search(
        csp, select_unassigned_variable=first_unassigned_variable,
        order_domain_values=ascending_values, inference=no_inference,
    )
    if assignment is None:
        return None
    grid = [[assignment[r, c] for c in range(puzzle.size)] for r in range(puzzle.size)]
    if not validate_solution(puzzle, grid):
        raise RuntimeError("solver returned a grid that failed independent validation")
    return grid
