# Futoshiki: Constraint Satisfaction and Search

An experimental study of variable-ordering heuristics and constraint propagation for solving Futoshiki puzzles using Python and constraint satisfaction techniques.

## Motivation

Futoshiki is a logic puzzle on an N × N grid. Each row and column must contain the integers 1 through N exactly once, and specified pairs of neighboring cells must satisfy inequality constraints. The combination of Latin-square constraints and inequalities makes Futoshiki a useful problem for studying the interaction between search and inference in constraint satisfaction problems (CSPs).

## Research question

How do variable-ordering heuristics and constraint propagation affect the efficiency of solving Futoshiki puzzles of different sizes and difficulty levels?

The study aims to examine whether reducing the search effort also reduces runtime, and how the trade-off changes as the puzzle size and constraint density vary.

## Approach

- Model each cell as a variable with domain {1, ..., N}; prefilled cells have singleton domains.
- Represent row and column uniqueness with pairwise inequality constraints (`!=`).
- Represent specified neighboring-cell inequalities with strict `<` or `>` constraints.
- Use backtracking search and compare minimum remaining values (MRV), forward checking (FC), and maintaining arc consistency (MAC).
- Reuse relevant algorithms from [AIMA Python](https://github.com/aimacode/aima-python), with upstream attribution and a recorded revision.
- Independently validate every returned solution.

## Planned experiments

| Configuration | Variable ordering | Inference |
| --- | --- | --- |
| BT | Fixed row-major | None |
| BT-MRV | MRV | None |
| BT-FC | Fixed row-major | Forward checking |
| BT-MRV-FC | MRV | Forward checking |
| BT-MAC | Fixed row-major | MAC |
| BT-MRV-MAC | MRV | MAC |

The initial design uses 5×5, 6×6 and 7×7 puzzles, with three planned constraint-density groups per size. All configurations will solve the same instances under comparable conditions. Evaluation will include runtime, assignment count, backtrack count, and solve rate. Constraint density is an experimental factor, not a verified measure of difficulty.

See [experimental design](docs/experimental-design.md) for the proposed protocol and [puzzle format](data/puzzles/README.md) for the input schema.

## Repository structure

```text
Futoshiki/
├── README.md
├── AGENTS.md
├── .gitignore
├── requirements.txt
├── src/futoshiki/      # Model, validation, solver and experimental code
├── tests/             # Correctness tests
├── data/puzzles/      # Puzzle instances and metadata
├── results/           # Raw experimental results
├── figures/           # Plots generated from results
└── docs/              # Research protocol, references and report guidance
```

## Getting started

Python 3.9 or later is the initial development target. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
PYTHONPATH=src python -m unittest discover -s tests -v
```

The baseline and tests use only the Python standard library; `requirements.txt` currently installs no third-party packages. A minimal MIT-licensed AIMA Python subset is included in the repository at exact revision `f2b817e70b5f52dbb1cdc35cf5aff209779ead77`. See the [source, dependency, license and modification record](src/futoshiki/_vendor/aima/README.md). Python 3.9+ is the syntax target; execution has been tested on Python 3.14.7.

## Solve a puzzle

From the repository root with the virtual environment active:

```bash
PYTHONPATH=src python -m futoshiki data/puzzles/example_5x5.json
```

The command prints a solution only after independent validation. It exits with status 0 on success, 1 for an unsatisfiable puzzle, and 2 for a file or input-format error. The example produces:

```text
example_5x5: solved; independent validation passed.
1 2 3 4 5
2 1 4 5 3
3 4 5 1 2
5 3 1 2 4
4 5 2 3 1
```

`model.load_puzzle(path)` reads the existing JSON format and checks its structure, coordinate bounds, integer values and adjacency. Malformed puzzles raise `ValueError`; file errors propagate as `OSError`. Contradictory constraints are accepted as structurally valid puzzles so search can report unsatisfiability.

`model.build_csp(puzzle)` builds an AIMA `CSP` with `(row, column)` variables, domains `1..N`, singleton domains for givens, and every other cell in the same row or column as a neighbor. The binary constraint callback combines pairwise `!=` with any specified strict inequality, checking either argument order. All neighboring inequalities already join row or column peers.

`solver.solve(puzzle)` constructs fresh CSP state and calls AIMA's backtracking search with fixed row-major variables, ascending value ordering, and no inference. It returns a grid or `None` if search exhausts all possibilities. `validation.validate_solution(puzzle, grid)` independently checks shape, integer range, row and column permutations, givens and inequalities without consulting the CSP or AIMA. A returned invalid grid raises `RuntimeError` in the solver.

Tests cover loading, malformed inputs, representation, both inequality directions, valid and invalid solutions, fresh search state, deterministic solving, and unsatisfiable givens and inequalities.

## Reproducibility

Keep puzzle instances, seeds, algorithm settings, raw measurements, and the Python/AIMA versions used for the final experiments. Store generated figures alongside the corresponding raw data. No benchmark values or performance conclusions are included until experiments have been run.

## Project status

Phases 1 & 2 implement loading, the CSP model, baseline backtracking and independent validation. The included example puzzle has been solved and validated; it remains a development fixture with no uniqueness claim. MRV, FC, MAC, puzzle generation, benchmark datasets, measurements and final analysis remain pending. Baseline search is exhaustive and recursive, with no timeout or scalability guarantee for large puzzles. No experimental results are generated in this phase.

## References and acknowledgments

See [research references and software attribution](docs/references.md). The final report will include a full bibliography and a description of any generative AI assistance actually used.

**Author:** Hao Wang
