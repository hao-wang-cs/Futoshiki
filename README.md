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

The dataset contains 45 verified unique puzzles: five per size (5×5, 6×6, 7×7) and density category (Easy, Medium, Hard). All six configurations use these same instances. Evaluation will include runtime, assignment count, backtrack count, and solve rate. Category names describe clue density, not verified solving difficulty.

See [experimental design](docs/experimental-design.md) for the protocol and [puzzle format](data/puzzles/README.md) for the input schema.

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

The solver and tests use only the Python standard library; `requirements.txt` currently installs no third-party packages. A minimal MIT-licensed AIMA Python subset is included in the repository at exact revision `f2b817e70b5f52dbb1cdc35cf5aff209779ead77`. See the [source, dependency, license and modification record](src/futoshiki/_vendor/aima/README.md). Python 3.9+ is the syntax target; execution has been tested on Python 3.14.7.

## Solve a puzzle

From the repository root with the virtual environment active:

```bash
PYTHONPATH=src python -m futoshiki data/puzzles/example_5x5.json
```

Select any configuration and optionally set a search deadline in seconds:

```bash
PYTHONPATH=src python -m futoshiki data/puzzles/example_5x5.json --configuration BT-MRV-MAC --timeout 10
PYTHONPATH=src python -m futoshiki --help
```

Configuration names are `BT`, `BT-FC`, `BT-MAC`, `BT-MRV`, `BT-MRV-FC`, and `BT-MRV-MAC`, as listed above. `BT` is the default. All use ascending numeric values, including after domain restoration. Default variables are selected in row-major order; MRV chooses the fewest currently legal values with row-major ties. FC uses AIMA Forward Checking; MAC uses AIMA MAC with AC-3 and its deterministic insertion-ordered arc queue, without a domain-priority arc heuristic. There is no initial propagation pass; inference runs after each search assignment.

The CLI prints status, configuration, elapsed seconds, assignments, and backtracks. A solved grid is printed only after independent validation. Exit codes are 0 for solved, 1 for unsatisfiable, 2 for a file/input/option error, and 3 for timeout. An omitted timeout means unlimited search; zero immediately times out. Negative and nonfinite limits are rejected.

Search measurements use the same instrumentation in every configuration:

- **Elapsed seconds:** `time.perf_counter()` wall-clock duration of AIMA search, including ordering, inference, deadline/counter overhead and AIMA's final goal assertion. Excludes CSP construction, loading, grid conversion, independent validation and printing.
- **Assignments:** AIMA `CSP.assign` calls after a value passes the current-assignment conflict check. Includes givens when explicitly visited and repeated assignments to a cell. Conflict-rejected candidates and propagation-only domain reductions do not count.
- **Backtracks:** exhausted recursive search states returning `None`, including an exhausted root. A failed inference/value attempt is not separately counted; if all attempts fail, that search state counts once. A timeout exception does not count interrupted states as backtracks.
- **Status:** `solved` (independently validated), `unsatisfiable` (exhaustive search), or `timeout` (deadline reached, with partial counters and no grid). Invalid returned solutions raise `RuntimeError`; unexpected exceptions propagate rather than being labeled unsatisfiable.

Timeouts are cooperative: checked at recursive entry, before candidate values, before exhausted-state returns, during constraint checks (including inference), and after AIMA search/goal checking. They are not strict operating-system kill deadlines and can overshoot during unchecked Python operations. Timeouts discard the run's CSP; the next run always builds fresh state.

`model.load_puzzle(path)` reads the existing JSON format and checks its structure, coordinate bounds, integer values and adjacency. Malformed puzzles raise `ValueError`; file errors propagate as `OSError`. Contradictory constraints are accepted as structurally valid puzzles so search can report unsatisfiability.

`model.build_csp(puzzle)` builds an AIMA `CSP` with `(row, column)` variables, domains `1..N`, singleton domains for givens, and every other cell in the same row or column as a neighbor. The binary constraint callback combines pairwise `!=` with any specified strict inequality, checking either argument order. All neighboring inequalities already join row or column peers.

`solver.solve_with_metrics(puzzle, configuration="BT", timeout_seconds=None)` returns a `SolveResult` containing `configuration`, `timeout_seconds`, `status`, `grid`, `elapsed_seconds`, `assignments`, and `backtracks`. The grid is `None` unless solved. Each call builds a fresh CSP, including fresh domains, counters and deadline state. `solver.solve(puzzle)` remains the baseline compatibility API returning a validated grid or `None`.

`validation.validate_solution(puzzle, grid)` independently checks shape, integer range, row and column permutations, givens and inequalities without consulting the CSP or AIMA.

Tests cover loading and modeling, independent validation, all six configurations, hand-counted metrics, unsatisfiability, option validation, cooperative timeouts with partial counters, repeat-run isolation, ordering/propagation behavior, CLI exit codes and determinism across hash seeds. Run them with the command in Getting started.

## Reproducibility

Keep puzzle instances, seeds, algorithm settings, raw measurements, and the Python/AIMA versions used for the final experiments. Store generated figures alongside the corresponding raw data. Phase 5 preserves pilot and formal observations with environment metadata under `results/`.

## Generate and validate the dataset

The committed dataset is in [data/puzzles/generated](data/puzzles/generated), with a [manifest](data/puzzles/generated/manifest.json). Each category has exactly the following numbers of givens / inequalities:

| Size | Easy | Medium | Hard |
| --- | --- | --- | --- |
| 5×5 | 13 / 26 | 9 / 20 | 6 / 16 |
| 6×6 | 18 / 39 | 13 / 30 | 9 / 24 |
| 7×7 | 25 / 55 | 17 / 42 | 12 / 34 |

Inequalities are sampled from the `2N(N−1)` orthogonally adjacent edges. Given cells and edges are sampled without replacement from a Latin square randomized by row, column and symbol permutations. Only candidates with exactly one independently enumerated solution are accepted. The first acceptable candidate is used; no experimental algorithm performance is consulted.

From the repository root:

```bash
PYTHONPATH=src python3 -m futoshiki.dataset validate data/puzzles/generated
# New paths are required to avoid overwriting existing data:
PYTHONPATH=src python3 -m futoshiki.dataset generate /tmp/futoshiki-reproduction
PYTHONPATH=src python3 -m futoshiki.dataset pilot /tmp/futoshiki-pilot.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite regenerates all 45 puzzles and compares all 46 JSON files byte for byte with the committed dataset. The independent audit checks counts, IDs, seed schedule, stored source solutions, exact-instance duplicates and uniqueness. It does not use AIMA search or collect formal runtime measurements. See the [generation protocol and pilot outcomes](docs/experimental-design.md#phase-4-generation-protocol) for fixed seeds, budgets, acceptance rules and limitations.

## Project status

Phases 1–4 implement loading, the CSP model, six AIMA search configurations, metrics, configurable timeouts, CLI selection, independent validation and reproducible dataset generation. All configurations have solved and independently validated the development example; that example remains outside the dataset and has no uniqueness claim. The dataset contains 45 puzzles with independently verified unique solutions. All 48 tests passed on Python 3.14.7. Python 3.9+ remains a syntax target, not a tested compatibility matrix.

Search remains recursive and may hit Python's recursion limit on large puzzles. Cooperative deadline checks and instrumentation add overhead; runtime is not deterministic even when grids and counters are. Phase 5 implements sequential controlled benchmarking and records the complete formal experiment. Statistical analysis and final reporting remain pending. The small density-based dataset samples a restricted Latin-square family and does not establish difficulty rankings or broad generalizability.

## References and acknowledgments

See [research references and software attribution](docs/references.md). The final report will include a full bibliography and a description of any generative AI assistance actually used.

**Author:** Hao Wang

## Run the controlled benchmark

```bash
PYTHONPATH=src python3 -m futoshiki.benchmark results/new-pilot --pilot
PYTHONPATH=src python3 -m futoshiki.benchmark results/new-formal
```

The pilot uses nine puzzles × six configurations once. Formal defaults are all 45 verified puzzles × six configurations × three repetitions (810 runs), a 10-second cooperative search timeout and a globally shuffled run order with seed **452105**. Runs are sequential, with fresh CSP state, ascending values and row-major ties. Existing directories cannot be overwritten. Audit, loading, construction and independent validation are excluded from search timing. macOS execution needs permission to read CPU and memory information through `sysctl` and `vm_stat`.

See [the frozen protocol](results/protocol.json), [pilot observations](results/pilot/raw.csv), [formal observations](results/formal/raw.csv), [environment](results/formal/environment.json) and [preliminary counts](results/formal/summary.json). All timeout rows are retained with partial counters and measured durations; exclude these censored observations from successful-runtime summaries. Unexpected solver results stop execution after preserving the error row. The runner verifies exact coverage by rereading the final CSV. See [experimental design](docs/experimental-design.md#phase-5-controlled-benchmark) for measurement definitions and reproduction limitations.

Phase 5 implementation and documentation were developed with OpenAI Codex assistance; measurements were produced by actual local execution, without editing observations. Comprehensive analysis and figures are reserved for Phase 6.

The completed formal experiment contains **810 runs: 807 solved, 3 timed out, 0 invalid solutions, and 0 unexpected errors**. Each expected puzzle/configuration/repetition combination occurs exactly once. All three timeouts are BT on `futo-7-hard-01` (one per repetition); the other five configurations each solved 135/135 runs. These are preliminary counts, not statistical evidence of general superiority.
