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
| Runtime | `perf_counter()` seconds around AIMA search; includes variable/value ordering, inference, deadline/counter overhead and AIMA final goal checking; excludes CSP construction, file loading, grid conversion, independent validation and output |
| Assignments | Calls to `CSP.assign` after a value passes the assignment-conflict check, including explicitly visited givens and repeated assignments; excludes rejected candidates and inferred domain reductions |
| Backtracks | Exhausted recursive search states returning `None`, including an exhausted root; inference failure alone does not increment the count; timeout-unwound frames do not count |
| Status | API returns `solved`, `timeout`, or `unsatisfiable`; invalid solutions raise `RuntimeError`, other errors propagate and must be recorded as errors by the future experiment runner |
| Solve rate | Valid solved runs divided by all attempted runs |

### Implemented Phase 3 controls

The six configurations in the root README use identical measurement code and ascending value ordering. MRV breaks ties in row-major order and counts values consistent with the current assignment even when no inference is enabled. AIMA's original domain-length shortcut is unsuitable for that case because `suppose` initializes domain storage without pruning neighbors. Default ordering remains fixed row-major.

Forward Checking is the pinned AIMA implementation. MAC is AIMA's MAC calling AIMA AC-3 with `no_arc_heuristic` and the insertion-ordered `ArcQueue`. This avoids a third-party sorted-set dependency. No initial arc-consistency pass is performed. Propagation after every assignment is included in search timing. See the [complete local modification record](../src/futoshiki/_vendor/aima/README.md).

`solve_with_metrics` builds fresh CSP state outside the timed section. A missing timeout means unlimited search; a finite nonnegative seconds limit starts with the timed search, and zero times out before assignments. Cooperative checks occur during search and constraint evaluation, including MRV and propagation; unchecked operations can overshoot the limit. The result retains partial counters and elapsed time on timeout, discards partial assignments and never labels that run unsatisfiable. A completed root exhaustion counts as one backtrack; an interrupted root does not.

No seeds are required for these deterministic configurations: the MRV random tie-break was removed. Future dataset-generation seeds and environment metadata must still be recorded. The development fixture checks are correctness verification, not formal benchmarking. No experimental timeout/repetition policy has been selected yet.

## Raw data schema

Suggested CSV columns: `puzzle_id,size,group,givens,inequalities,seed,configuration,repeat,timeout_seconds,elapsed_seconds,assignments,backtracks,status,valid_solution`.

Record missing counter values explicitly if a run terminates before they can be captured. Never silently drop failed or timed-out runs. Report timed-out counts separately from runtime summaries on solved instances.

## Analysis

Compare paired results on the same puzzles. Report runtime and search effort by size, group, and configuration; use medians and variability where appropriate. Examine whether the extra cost of propagation is offset by reduced search, and discuss interactions, anomalies, limitations and threats to validity. Do not assume MAC or MRV is always faster.

## Planned figures

Runtime by size/configuration, assignments or backtracks by configuration, and solve rate (if timeouts occur). Include units, sample counts and aggregation rules.
