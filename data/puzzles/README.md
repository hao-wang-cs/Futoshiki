# Puzzle format

Each JSON file describes one puzzle. Use zero-based `[row, column]` cell coordinates. A given has a `cell` and `value`; an inequality has `less` and `greater` cells, and means the first cell's value must be strictly smaller than the second's. Inequality cells must be orthogonally adjacent. Row and column uniqueness is implicit.

`example_5x5.json` is a smoke-test fixture consistent with the cyclic Latin square; it has not been tested for uniqueness. It is excluded from the final benchmark unless explicitly selected and documented.

Required top-level fields are a nonempty string `id`, a positive integer `size`, and the arrays `givens` and `inequalities` (which may be empty). Given values must be integers from 1 to N. Coordinates must be two integers in range; JSON booleans are not accepted as integers. Each cell may appear at most once in `givens`. Additional metadata fields are ignored. Duplicate inequalities are harmless; opposing inequalities and conflicting row/column givens are accepted and make the puzzle unsatisfiable.
