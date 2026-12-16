# Experimental design

## Objective

Isolate the effects of MRV and constraint propagation, including their interaction, in a controlled comparison of Futoshiki solving configurations.

## Factors

- Grid size: 5, 6, 7.
- Variable ordering: fixed row-major or MRV (deterministic row-major tie-break).
- Inference: none, forward checking, or MAC.
- Instance group: three fixed clue-count categories named Easy, Medium and Hard, as defined below. Record givens and inequalities separately. These groups are not assumed to be actual solving difficulty levels.
- Sample: five distinct instances per size/group (45 instances total; 270 instance/configuration pairs before repetitions). Phase 4 met this target without adjusting the counts after the feasibility pilot.

## Instance generation

Use the committed `data/puzzles/generated/manifest.json` for every configuration, in its fixed listed order (or apply the same predeclared run-order randomization to all configurations). The development example is excluded. Every accepted instance has exactly one solution, verified independently of the six AIMA configurations.

### Phase 4 generation protocol

`generation.py` permutes rows, columns and symbols of the cyclic square `(r+c) mod N` using a fresh `random.Random(seed)` per candidate. It samples given cells and orthogonally adjacent edges without replacement; each sampled inequality points from the smaller to the larger source value. Clues are sorted before serialization. The existing required JSON fields are unchanged; an additional `solution` field stores the source grid for independent validation and is ignored by puzzle loading and solving.

The following **exact counts** define the categories, frozen after the preliminary feasibility check. They approximate 50% / 35% / 25% given density and 65% / 50% / 40% edge density. The table, rather than a rounding rule, is authoritative. The edge universe has `2N(N−1)` members.

| N | Cells | Edges | Easy givens / inequalities | Medium givens / inequalities | Hard givens / inequalities |
| --- | --- | --- | --- | --- | --- |
| 5 | 25 | 40 | 13 / 26 | 9 / 20 | 6 / 16 |
| 6 | 36 | 60 | 18 / 39 | 13 / 30 | 9 / 24 |
| 7 | 49 | 84 | 25 / 55 | 17 / 42 | 12 / 34 |

The independent `uniqueness.py` enumerator uses row/column sets, direct inequality checks, ascending values and MRV with row-major ties. It does not import the CSP builder or AIMA. Every completed grid is also passed through `validate_solution`. It stops after two distinct grids; zero after exhaustive search means unsatisfiable, one after exhaustive search means unique, and two means multiple. A budget-exhausted search is `limit`, even if it found one solution. Each verification has at most **100,000 recursive entries**, including the root. This deterministic work budget avoids machine-speed-dependent acceptance; there is no wall-clock cutoff. At sizes 5–7 each entry scans at most 49 cells with at most 7 candidate values. Each puzzle slot permits at most **500 candidates**; failure raises an error rather than changing definitions or accepting an unverified puzzle.

For size `N`, category index `d` (Easy=0, Medium=1, Hard=2), puzzle index `k=1..5`, and attempt offset `a=0..499`, the candidate seed is:

```text
452104 + N*1000000 + d*100000 + k*1000 + a
```

Slots are visited by increasing size, category order Easy/Medium/Hard, then puzzle index. Accept the first exhaustively unique candidate whose canonical constraint identity has not appeared before. Identity consists of size, sorted givens and sorted distinct oriented inequalities; IDs, array order and source solution metadata are ignored. Repeated inequality clues are forbidden in this dataset. The manifest records accepted seed, counts, category, uniqueness status, verification node count, attempts and rejection totals. The schedule records rejected seeds implicitly. No candidate is selected based on an experimental configuration's speed, assignment count or comparative performance.

The pilot uses ten independent candidates per size/category: seed `90000000 + N*10000 + d*100 + i`, `i=0..9`. These seeds are disjoint from final-generation seeds. It tests uniqueness feasibility only, using the same 100,000-entry budget, and does not measure the six configurations. Full per-seed statuses and node counts are preserved in [generation-pilot.json](generation-pilot.json).

| N | Easy unique / 10 | Medium unique / 10 | Hard unique / 10 |
| --- | --- | --- | --- |
| 5 | 10 | 10 | 8 |
| 6 | 10 | 7 | 3 |
| 7 | 10 | 10 | 1 |

All other pilot candidates had multiple solutions; none were unsatisfiable or budget-limited. The largest pilot search used 440 entries. These observed yields supported retaining all nine count settings and the 45-puzzle target. Final generation examined **80 candidates**, rejecting **35 multiple-solution candidates**; no duplicates or limit results were encountered. At most 13 attempts were required for one accepted slot; the largest accepted-puzzle verification used 367 entries. These are generation checks, not formal solver benchmark results.

`dataset.validate_dataset` reloads all 45 puzzles, checks exact size/category composition, clue counts, duplicate constraints, manifest metadata and seed schedule, regenerates the accepted candidate from its seed, independently validates the stored source solution, and exhaustively rechecks uniqueness. Tests additionally regenerate the entire dataset and compare all 46 JSON files byte for byte, reproducing rejected-candidate selection as well. Run generation, audit and the pilot with the root README commands; generate to a new directory to preserve the committed dataset.

Reproduction was checked on Python 3.14.7 using only the standard library. Use that Python version for byte-identical reproduction; sampling/shuffling behavior is not promised across every Python release. No timestamps, timings or machine-specific paths are serialized.

Limitations: row/column/symbol permutation samples a restricted family of cyclic Latin squares, not all Latin squares uniformly. Uniqueness rejection further biases the sample toward puzzles readily verified within the budget. Exact duplicate instances are excluded, but puzzles equivalent under symmetry are not explicitly excluded. Five instances per cell is a small sample. Density labels do not establish that Hard takes longer than Medium or Easy, or that any configuration is superior. Formal difficulty remains to be studied; Phase 5 benchmark observations are recorded below.

## Controls

Use identical instances, deterministic value ordering (ascending), and a consistent tie-breaking policy. Ensure the implementation honors these policies even after domain restoration. Construct a fresh CSP for each run. Use one machine and Python environment, record the exact AIMA revision, and apply the same documented timeout across configurations. Choose timeout and repetition count after a pilot and before the final runs. Time solving only, not file loading, plotting or independent validation. Document whether initial propagation is included in the timed algorithm.

## Metrics

| Metric | Definition |
| --- | --- |
| Runtime | `perf_counter()` seconds around AIMA search; includes variable/value ordering, inference, deadline/counter overhead and AIMA final goal checking; excludes CSP construction, file loading, grid conversion, independent validation and output |
| Assignments | Calls to `CSP.assign` after a value passes the assignment-conflict check, including explicitly visited givens and repeated assignments; excludes rejected candidates and inferred domain reductions |
| Backtracks | Exhausted recursive search states returning `None`, including an exhausted root; inference failure alone does not increment the count; timeout-unwound frames do not count |
| Status | API returns `solved`, `timeout`, or `unsatisfiable`; invalid solutions raise `RuntimeError`, other errors propagate and must be recorded as errors by the experiment runner |
| Solve rate | Valid solved runs divided by all attempted runs |

### Implemented Phase 3 controls

The six configurations in the root README use identical measurement code and ascending value ordering. MRV breaks ties in row-major order and counts values consistent with the current assignment even when no inference is enabled. AIMA's original domain-length shortcut is unsuitable for that case because `suppose` initializes domain storage without pruning neighbors. Default ordering remains fixed row-major.

Forward Checking is the pinned AIMA implementation. MAC is AIMA's MAC calling AIMA AC-3 with `no_arc_heuristic` and the insertion-ordered `ArcQueue`. This avoids a third-party sorted-set dependency. No initial arc-consistency pass is performed. Propagation after every assignment is included in search timing. See the [complete local modification record](../src/futoshiki/_vendor/aima/README.md).

`solve_with_metrics` builds fresh CSP state outside the timed section. A missing timeout means unlimited search; a finite nonnegative seconds limit starts with the timed search, and zero times out before assignments. Cooperative checks occur during search and constraint evaluation, including MRV and propagation; unchecked operations can overshoot the limit. The result retains partial counters and elapsed time on timeout, discards partial assignments and never labels that run unsatisfiable. A completed root exhaustion counts as one backtrack; an interrupted root does not.

No seeds are required for these deterministic configurations: the MRV random tie-break was removed. Future dataset-generation seeds and environment metadata must still be recorded. The development fixture checks are correctness verification, not formal benchmarking. Phase 5 freezes the timeout at 10 seconds and uses three repetitions.

## Raw data schema

Implemented CSV columns: `puzzle_id,board_size,difficulty,givens,inequalities,configuration,variable_ordering,inference,repetition,elapsed_seconds,assignments,backtracks,status,solution_validation,error`. Seed and timeout are constant within an experiment and recorded in its environment JSON.

Record missing counter values explicitly if a run terminates before they can be captured. Never silently drop failed or timed-out runs. Report timed-out counts separately from runtime summaries on solved instances.

## Analysis

Compare paired results on the same puzzles. Report runtime and search effort by size, group, and configuration; use medians and variability where appropriate. Examine whether the extra cost of propagation is offset by reduced search, and discuss interactions, anomalies, limitations and threats to validity. Do not assume MAC or MRV is always faster.

## Planned figures

Runtime by size/configuration, assignments or backtracks by configuration, and solve rate (if timeouts occur). Include units, sample counts and aggregation rules.

## Phase 5 controlled benchmark

The pre-formal decision is preserved in `results/protocol.json`. The pilot selected the first puzzle in each of the nine size/density groups, running all six configurations once (54 runs). It returned 53 valid solutions and one timeout (BT, futo-7-hard-01), with no invalid solutions or unexpected errors. The longest successful pilot run was 0.372068 seconds. Retain the provisional 10-second timeout: nearly all pilot runs finished well within it, while preserving baseline timeouts permits comparison of solve rate under a practical budget. The pilot is small and does not guarantee all formal runs will complete. No setting was adjusted after formal execution started.

The formal schedule contains 45 × 6 × 3 = 810 runs. Build tuples in manifest order, configuration dictionary insertion order, then repetitions 1–3; apply one global `random.Random(452105).shuffle`. Runs execute sequentially in one Python process, without parallel solver workers or a warm-up stage. Pilot observations remain separate and never enter the formal CSV. Each call creates fresh CSP state; ascending values, row-major ties and no initial propagation remain as implemented in Phase 3.

Run from the repository root:

```bash
PYTHONPATH=src python3 -m futoshiki.benchmark results/new-pilot --pilot
PYTHONPATH=src python3 -m futoshiki.benchmark results/new-formal
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Use new output directories: existing experiments are never overwritten. Default settings are 10 seconds and seed 452105; `--timeout` and `--seed` support separately identified future experiments, not retrospective changes to this experiment. Python version and source/input SHA-256 digests are recorded for reproduction. Runtime observations will vary across machines and executions.

Before any timed run the runner audits all 45 puzzles, including independent uniqueness checks, and loads inputs. Every returned grid is checked by the independent validator outside search timing, in addition to the solver's validation. Every row is flushed immediately. Unexpected exceptions, invalid grids, or unsatisfiable results are preserved as error observations and stop execution for investigation. Exceptions before metrics return use empty counter/time cells rather than invented measurements. A stopped experiment has no completion timestamp or summary. Timeout rows retain measured elapsed time and partial counters, with validation `not_returned`; they are censored observations, never successful solution times. Cooperative deadlines can overshoot slightly.

On completion the runner rereads the CSV and checks its combination multiset against the entire expected schedule, rejecting duplicates, missing rows and unexpected combinations. Environment JSON records OS, Python, CPU, total physical memory and an available-memory snapshot (macOS `vm_stat`, including page size and free/inactive/purgeable page counts), Git HEAD and working tree status, exact source hashes, input hashes, UTC timestamps, timer, timeout, ordering and AIMA revision. Git HEAD identifies the dataset base because the benchmark was executed before the requested final commit; source hashes identify the uncommitted benchmark implementation precisely. Memory is a snapshot, not a guarantee during execution. System load, CPU frequency and other applications are not controlled. No CPU affinity or process isolation is used.

Statistical comparisons, uncertainty estimates and publication figures are deferred to Phase 6. Density categories remain clue-count labels, not established difficulty rankings.

### Preliminary observed results

The completed formal CSV has all 810 distinct expected combinations exactly once: 807 valid solved runs, three timeouts, zero invalid solutions and zero unexpected errors. BT solved 132/135 runs; every other configuration solved 135/135. All three timeouts were BT on `futo-7-hard-01`, one in each repetition. The maximum successful BT duration was 5.344514 seconds. No formal settings changed. A separate Cartesian-product check confirmed complete coverage, valid status for every solved row, and agreement of the raw-file and source hashes. All 48 tests passed after completion. These descriptive observations do not establish broad performance rankings.
