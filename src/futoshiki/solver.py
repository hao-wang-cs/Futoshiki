"""Controlled AIMA backtracking configurations and per-run search measurements."""

from dataclasses import dataclass
from math import isfinite
from time import perf_counter
from typing import List, Optional

from ._vendor.aima.csp import (
    backtracking_search, first_unassigned_variable, forward_checking, mac, mrv, no_inference,
)
from .model import build_csp
from .validation import validate_solution

CONFIGURATIONS = {
    'BT': (first_unassigned_variable, no_inference),
    'BT-FC': (first_unassigned_variable, forward_checking),
    'BT-MAC': (first_unassigned_variable, mac),
    'BT-MRV': (mrv, no_inference),
    'BT-MRV-FC': (mrv, forward_checking),
    'BT-MRV-MAC': (mrv, mac),
}


@dataclass(frozen=True)
class SolveResult:
    """One run; timeout counters include only work completed before interruption."""

    configuration: str
    timeout_seconds: Optional[float]
    status: str
    grid: Optional[List[List[int]]]
    elapsed_seconds: float
    assignments: int
    backtracks: int


def ascending_values(var, assignment, csp):
    """Keep value ordering fixed even after AIMA restores a domain."""
    return sorted(csp.choices(var))


def solve_with_metrics(puzzle, configuration='BT', timeout_seconds=None):
    """Run fresh search; see docs/experimental-design.md for measurement semantics.

    None disables the deadline; zero times out before search. Invalid options
    raise ValueError. Unexpected errors and invalid returned solutions propagate.
    """
    if configuration not in CONFIGURATIONS:
        raise ValueError(f'unknown configuration: {configuration}')
    if timeout_seconds is not None and (
        type(timeout_seconds) not in (int, float)
        or not isfinite(timeout_seconds) or timeout_seconds < 0
    ):
        raise ValueError('timeout must be a finite nonnegative number of seconds')
    select_variable, inference = CONFIGURATIONS[configuration]
    csp = build_csp(puzzle)
    relation = csp.constraint_relation
    deadline = None

    def check_timeout():
        if deadline is not None and perf_counter() >= deadline:
            raise TimeoutError('search deadline reached')

    def timed_constraint(*args):
        check_timeout()
        return relation(*args)

    csp.constraint_relation = timed_constraint
    start = perf_counter()
    if timeout_seconds is not None:
        deadline = start + timeout_seconds
    try:
        assignment = backtracking_search(
            csp, select_unassigned_variable=select_variable,
            order_domain_values=ascending_values, inference=inference,
            check_timeout=check_timeout,
        )
        status = 'solved' if assignment is not None else 'unsatisfiable'
    except TimeoutError:
        assignment = None
        status = 'timeout'
    elapsed = perf_counter() - start
    grid = None
    if assignment is not None:
        grid = [[assignment[r, c] for c in range(puzzle.size)] for r in range(puzzle.size)]
        if not validate_solution(puzzle, grid):
            raise RuntimeError('solver returned a grid that failed independent validation')
    return SolveResult(configuration, timeout_seconds, status, grid, elapsed,
                       csp.nassigns, csp.nbacktracks)


def solve(puzzle):
    """Compatibility API: baseline grid or None for an unsatisfiable puzzle."""
    return solve_with_metrics(puzzle).grid
