# Experimental design (proposed)

## Objective

Isolate the effects of MRV and constraint propagation, including their interaction, in a controlled comparison of Futoshiki solving configurations.

## Factors

- Grid size: 5, 6, 7.
- Variable ordering: fixed row-major or MRV (deterministic row-major tie-break).
- Inference: none, forward checking, or MAC.
- Instance group: three planned levels of constraint density. Record given counts and inequality counts separately; define exact thresholds before benchmarking. These groups are not assumed to be actual difficulty levels.
- Initial sample target: five distinct instances per size/group (45 instances total; 270 instance/configuration pairs before repetitions). Adjust the scope if pilot runs show it is impractical, and record any changes before the final comparison.

## Instance generation

Generate a valid Latin square, choose given cells and neighboring inequalities consistent with that square, and save the resulting instance and seed. Avoid duplicate instances. Confirm that every puzzle is satisfiable. If the study requires standard unique-solution puzzles, check uniqueness independently before including them; otherwise disclose that multiple solutions may be possible and solve for any valid solution. Keep pilot fixtures separate from the final dataset.

## Controls

Use identical instances, deterministic value ordering (ascending), and a consistent tie-breaking policy. Ensure the implementation honors these policies even after domain restoration. Construct a fresh CSP for each run. Use one machine and Python environment, record the exact AIMA revision, and apply the same documented timeout across configurations. Choose timeout and repetition count after a pilot and before the final runs. Time solving only, not file loading, plotting or independent validation. Document whether initial propagation is included in the timed algorithm.

## Metrics

| Metric | Definition |
| --- | --- |
| Runtime | Wall-clock seconds spent in the solver, measured with a monotonic high-resolution clock |
| Assignments | Number of search assignments, not just final grid cells |
| Backtracks | Number of failed recursive search states returning to their caller; implement and document consistently |
| Status | Solved, timeout, unsatisfiable, invalid solution, or error |
| Solve rate | Valid solved runs divided by all attempted runs |

AIMA's assignment counter can be used after verifying its semantics. Add consistent backtrack instrumentation rather than guessing from assignment counts.

## Raw data schema

Suggested CSV columns: `puzzle_id,size,group,givens,inequalities,seed,configuration,repeat,timeout_seconds,elapsed_seconds,assignments,backtracks,status,valid_solution`.

Record missing counter values explicitly if a run terminates before they can be captured. Never silently drop failed or timed-out runs. Report timed-out counts separately from runtime summaries on solved instances.

## Analysis

Compare paired results on the same puzzles. Report runtime and search effort by size, group, and configuration; use medians and variability where appropriate. Examine whether the extra cost of propagation is offset by reduced search, and discuss interactions, anomalies, limitations and threats to validity. Do not assume MAC or MRV is always faster.

## Planned figures

Runtime by size/configuration, assignments or backtracks by configuration, and solve rate (if timeouts occur). Include units, sample counts and aggregation rules.
