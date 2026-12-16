"""Load JSON puzzles and express their constraints as an AIMA CSP."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from ._vendor.aima.csp import CSP

Cell = Tuple[int, int]


@dataclass(frozen=True)
class Puzzle:
    """Validated puzzle structure; contradictions are allowed for search to detect."""

    id: str
    size: int
    givens: Tuple[Tuple[Cell, int], ...]
    inequalities: Tuple[Tuple[Cell, Cell], ...]

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id:
            raise ValueError("id must be a nonempty string")
        if type(self.size) is not int or self.size < 1:
            raise ValueError("size must be a positive integer")
        seen = set()
        for cell, value in self.givens:
            self._check_cell(cell)
            if cell in seen:
                raise ValueError("duplicate given cell")
            seen.add(cell)
            if type(value) is not int or not 1 <= value <= self.size:
                raise ValueError("given value must be an integer from 1 to size")
        for less, greater in self.inequalities:
            self._check_cell(less)
            self._check_cell(greater)
            if sum(abs(a - b) for a, b in zip(less, greater)) != 1:
                raise ValueError("inequality cells must be orthogonally adjacent")

    def _check_cell(self, cell):
        if (not isinstance(cell, tuple) or len(cell) != 2
                or any(type(x) is not int or not 0 <= x < self.size for x in cell)):
            raise ValueError("cell must contain two integer coordinates within the grid")


def load_puzzle(path):
    """Read the documented JSON format. Malformed puzzle data raises ValueError.

    File errors are propagated as OSError. Extra metadata fields are ignored.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    try:
        if (not isinstance(data, dict) or not isinstance(data["givens"], list)
                or not isinstance(data["inequalities"], list)):
            raise ValueError("givens and inequalities must be JSON arrays")
        return Puzzle(
            id=data["id"], size=data["size"],
            givens=tuple((tuple(g["cell"]), g["value"]) for g in data["givens"]),
            inequalities=tuple((tuple(i["less"]), tuple(i["greater"]))
                               for i in data["inequalities"]),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("puzzle must include id, size, givens and inequalities in the documented format") from exc


def build_csp(puzzle):
    """Create fresh search state with row-major variables and ascending domains."""
    cells = [(r, c) for r in range(puzzle.size) for c in range(puzzle.size)]
    givens = dict(puzzle.givens)
    domains = {cell: [givens[cell]] if cell in givens else list(range(1, puzzle.size + 1))
               for cell in cells}
    neighbors = {a: [b for b in cells if a != b and (a[0] == b[0] or a[1] == b[1])]
                 for a in cells}
    inequalities = set(puzzle.inequalities)

    def constraints(a, value_a, b, value_b):
        if (a[0] == b[0] or a[1] == b[1]) and value_a == value_b:
            return False
        if (a, b) in inequalities and not value_a < value_b:
            return False
        if (b, a) in inequalities and not value_b < value_a:
            return False
        return True

    return CSP(cells, domains, neighbors, constraints)
