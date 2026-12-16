# Puzzle format

Each JSON file describes one puzzle. Use zero-based `[row, column]` cell coordinates. A given has a `cell` and `value`; an inequality has `less` and `greater` cells, and means the first cell's value must be strictly smaller than the second's. Inequality cells must be orthogonally adjacent. Row and column uniqueness is implicit.

`example_5x5.json` is a smoke-test fixture consistent with the cyclic Latin square; it has not been tested for uniqueness. It is excluded from the final benchmark unless explicitly selected and documented.

Required top-level fields are a nonempty string `id`, a positive integer `size`, and the arrays `givens` and `inequalities` (which may be empty). Given values must be integers from 1 to N. Coordinates must be two integers in range; JSON booleans are not accepted as integers. Each cell may appear at most once in `givens`. Additional metadata fields are ignored. Duplicate inequalities are harmless; opposing inequalities and conflicting row/column givens are accepted and make the puzzle unsatisfiable.

## Experimental dataset

`generated/{N}x{N}/{easy,medium,hard}/` contains 45 puzzles (five per size/category). Each also stores an independently validated `solution` as optional metadata. Solvers receive only givens and inequalities; they never consult that field. `generated/manifest.json` records IDs, paths, sizes, categories, exact clue counts, seeds, unique-solution verification, verification node counts, candidate attempts and rejection counts. The manifest is the shared instance list for all six algorithms; do not glob the development example into experiments.

See the [exact definitions and generation protocol](../../docs/experimental-design.md#phase-4-generation-protocol) and [generation/audit commands](../../README.md#generate-and-validate-the-dataset). Category names refer to clue counts, not established solving difficulty. Every dataset puzzle is unique; this claim does not extend to `example_5x5.json`.
