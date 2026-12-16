# Puzzle format

Each JSON file describes one puzzle. Use zero-based `[row, column]` cell coordinates. A given has a `cell` and `value`; an inequality has `less` and `greater` cells, and means the first cell's value must be strictly smaller than the second's. Inequality cells must be orthogonally adjacent. Row and column uniqueness is implicit.

`example_5x5.json` is a smoke-test fixture consistent with the cyclic Latin square; it has not been tested for uniqueness. It is excluded from the final benchmark unless explicitly selected and documented.
