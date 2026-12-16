# Phase 5 observations

- `protocol.json`: decision frozen after the pilot and before formal execution.
- `pilot/raw.csv`: 54 runs; 53 solved, one timeout, no invalid solutions or errors.
- `formal/raw.csv`: 810 runs; 807 solved, three timeouts, no invalid solutions or errors.
- Each experiment's `environment.json`: hardware/software, memory snapshot, Git base and working tree status, source/input hashes, settings, timestamps and CSV hash.
- Each experiment's `summary.json`: completion counts, produced after CSV coverage verification.

All formal timeouts are BT on futo-7-hard-01, repetitions 1–3. Timeout durations are censored observations, not successful solution times. Raw files have not been edited. Dataset generation and uniqueness auditing are outside timed search. The formal source hashes match the committed benchmark source; Git HEAD during execution was the dataset base bebd463, before this results commit existed.

The formal experiment was sequential. An independent Cartesian-product audit verified each of the 810 combinations exactly once and checked recorded raw/source hashes. All 48 tests passed on Python 3.14.7. Density is not verified difficulty; this small restricted dataset and machine-specific timing limit generalization. Statistical analysis and publication figures are deferred to Phase 6. See ../docs/experimental-design.md and ../README.md for reproduction commands and definitions.
