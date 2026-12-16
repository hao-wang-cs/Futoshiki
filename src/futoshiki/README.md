# Implementation

Implemented modules:

- `model.py`: load puzzle instances and build the AIMA CSP representation.
- `solver.py`: baseline AIMA backtracking, fixed row-major variables and ascending values, with no inference.
- `validation.py`: independently verify a completed grid.
- `__main__.py`: command-line loading, solving and output.
- `_vendor/aima/`: pinned CSP subset with its source record and MIT license.

Future modules and features (not implemented):

- MRV, FC, MAC and experimental counter collection.
- `generate.py`: generate reproducible puzzle instances.
- `experiments.py`: run controlled comparisons and write raw CSV results.
- `plot_results.py`: generate figures from recorded data.

Keep the API and run commands documented in the root README as they are implemented.
