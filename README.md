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
python -m unittest discover -s tests -v
```

The current tests check the example fixture only. Solver and experiment commands will be documented when implemented. The AIMA dependency and its exact revision must be recorded before experiments are run; it is not installed by this scaffold.

## Reproducibility

Keep puzzle instances, seeds, algorithm settings, raw measurements, and the Python/AIMA versions used for the final experiments. Store generated figures alongside the corresponding raw data. No benchmark values or performance conclusions are included until experiments have been run.

## Project status

Initial research scaffold. The CSP model, solver integration, benchmark dataset, experiments and final analysis are pending. The included example puzzle is a development fixture, not a benchmark or a claim of unique solvability.

## References and acknowledgments

See [research references and software attribution](docs/references.md). The final report will include a full bibliography and a description of any generative AI assistance actually used.

**Author:** Hao Wang
