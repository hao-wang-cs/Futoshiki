# Implementation

Implemented modules:

- `model.py`: load puzzle instances and build the AIMA CSP representation.
- `solver.py`: six AIMA backtracking configurations, fresh state, ascending values, deterministic MRV, search metrics and cooperative timeouts.
- `validation.py`: independently verify a completed grid.
- `__main__.py`: command-line loading, configuration/timeout selection, status, metrics and validated-grid output.
- `generation.py`: seeded Latin squares, exact clue counts and duplicate-aware unique-candidate acceptance.
- `uniqueness.py`: independent bounded enumeration of up to two solutions.
- `dataset.py`: pilot checks, dataset generation, manifest writing and independent dataset audit CLI.
- `_vendor/aima/`: pinned CSP subset with its source record and MIT license.

Future modules and features (not implemented):

- `experiments.py`: run controlled comparisons and write raw CSV results.
- `plot_results.py`: generate figures from recorded data.

Keep the API and run commands documented in the root README as they are implemented.
