# Phase 6: analysis of the frozen formal experiment

## Evidence and integrity

This analysis builds on commit `e5be847`. It reads only the formal experiment; pilot runs are excluded. No solver, dataset, raw observation or frozen protocol was changed. The analysis does not rerun search. OpenAI Codex assisted with the analysis code, tests, figures and this document; every numerical observation derives from the committed formal CSV.

`results/analysis/integrity.json` confirms **810 runs, 807 valid solutions, three timeouts, zero invalid solutions and zero unexpected errors**. There are exactly 45 puzzles × six configurations × three repetitions, in the recorded globally shuffled order. The script verifies the raw CSV SHA-256 against the formal environment record, all recorded input/source hashes, puzzle metadata, algorithm settings, coverage, statuses, validation flags, finite positive durations, nonnegative integer counters, the frozen settings and the original completion summary. It rejects mismatches rather than repairing observations. This audits recorded validation outcomes; it cannot independently reconstruct solution grids absent from the CSV.

BT solved 132/135 runs (97.78%), corresponding to 44/45 puzzles (97.78%). Each other configuration solved 135/135 runs and 45/45 puzzles (100%). The three timeouts are all BT on `futo-7-hard-01`.

## Statistical units and calculations

Each distinct puzzle is an experimental instance. Three timing repetitions are technical measurements, not three independent puzzle samples. For each puzzle/configuration, take the **median successful search runtime**; assignment and backtrack summaries likewise use successful repetitions only. Across these instance medians, report the median and runtime Q1, Q3 and IQR (Q3−Q1). Quantiles linearly interpolate sorted observations at index `(n−1)p`, including the endpoints (type 7). For an even sample, the median averages the two central values. Overall summaries pool the balanced size/density design; size and density summaries contain 15 puzzles per configuration, with five per size/density cell. BT loses one solved puzzle in the 7×7/Hard cell.

Assignment and backtrack counts are identical across all three successful repetitions in **269/269 solved puzzle/configuration pairs** (807 successful runs); zero pairs show counter variation. This is empirical repeatability under this implementation and schedule, not a universal determinism claim. The timeout pair has no complete search counters. Its partial counters vary with how much work fits within the deadline.

Timeout durations are censored, never successful solution times. They contribute to run counts, timeout counts and success rates; all-timeout instances have blank runtime/search summary fields. `instances.csv` retains success and timeout counts and min/max counters across *all* repetitions, explicitly distinguishing partial timeout counters. A future mixed-outcome instance would have a median of successful repetitions in descriptive tables, but would be excluded from paired comparisons below. There are no mixed-outcome pairs in these results.

For each planned contrast A→B, match puzzle IDs and require **all three repetitions solved for both configurations**. Each per-puzzle speedup is `median_runtime_A / median_runtime_B`; report the median of these ratios, not the ratio of overall runtime medians. Values above 1 favor B; values below 1 favor A. Runtime faster-puzzle counts use strict comparisons without a practical-equivalence threshold. For search cost C, absolute saving is `C_A−C_B` and fractional reduction is `1−C_B/C_A`. Negative savings/reductions mean increased cost. Baseline zero counts make relative reduction undefined: leave it blank, retain absolute saving, and report its separate nonzero-denominator sample size. Do not add a pseudocount or interpret 0/0 as a 100% reduction.

Contrasts involving BT use **44 shared solved puzzles**, excluding only `futo-7-hard-01`. Every other contrast uses **all 45 puzzles**. Size strata have n=15/15/14 for BT contrasts and n=15 each otherwise; density strata have n=15/15/14 (Easy/Medium/Hard) for BT contrasts and n=15 each otherwise. Joint cells have n=5 except BT 7×7 Hard, n=4. `paired_instances.csv` lists every included ID and effect; `paired_summary.csv` provides overall, size, density and joint strata with their sample sizes. A common subset of all six configurations is the same 44 puzzles; comparisons among non-BT configurations retain the additional solved instance and therefore have a different population. No timeout is imputed into these ratios.

These are descriptive comparisons. No hypothesis tests, confidence intervals or statistical-significance claims are made. Repetition ranges in Figure 5 and IQRs in Figures 1–4 describe observed variation, not confidence intervals.

## Overall solved-only performance

Times below are milliseconds; CSVs store seconds. IQR is the interval width, not the Q1–Q3 range. Each row's search-cost medians use the same solved puzzles as its runtime median.

| Configuration | Solved puzzles | Runtime median (ms) | Runtime IQR (ms) | Median assignments | Median backtracks | Timeouts / runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BT | 44/45 | 1.719 | 5.950 | 330.5 | 305.5 | 3/135 |
| BT-MRV | 45/45 | 4.230 | 7.599 | 39 | 0 | 0/135 |
| BT-FC | 45/45 | 0.408 | 0.660 | 68 | 12 | 0/135 |
| BT-MRV-FC | 45/45 | 2.306 | 3.207 | 39 | 0 | 0/135 |
| BT-MAC | 45/45 | 1.217 | 1.976 | 46 | 2 | 0/135 |
| BT-MRV-MAC | 45/45 | 2.460 | 3.549 | 36 | 0 | 0/135 |

BT-FC has the smallest overall median runtime. BT-MRV-MAC has the smallest overall median assignment count. Reduced assignments/backtracks do not guarantee the shortest runtime. Unpaired overall medians alone should not be used as speedups, especially because BT's solved set differs.

## Paired factor effects

Search reductions are medians of per-puzzle percentages, calculated independently from the median absolute savings; their denominators can differ. The assignment-reduction n equals runtime n in every contrast.

| A → B | Runtime n | Median speedup A/B | B faster (puzzles) | Assignment reduction | Backtrack reduction (n with A>0) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BT → BT-MRV | 44 | 0.446× | 15 | 88.14% | 100% (43) |
| BT-FC → BT-MRV-FC | 45 | 0.195× | 3 | 33.62% | 100% (37) |
| BT-MAC → BT-MRV-MAC | 45 | 0.532× | 10 | 22.22% | 100% (24) |
| BT → BT-FC | 44 | 3.921× | 42 | 70.94% | 96.78% (43) |
| BT-MRV → BT-MRV-FC | 45 | 1.778× | 45 | 0% | 34.17% (22) |
| BT → BT-MAC | 44 | 1.284× | 23 | 81.75% | 99.81% (43) |
| BT-MRV → BT-MRV-MAC | 45 | 1.600× | 45 | 0% | 100% (22) |
| BT-FC → BT-MAC | 45 | 0.327× | 0 | 24.59% | 79.21% (37) |
| BT-MRV-FC → BT-MRV-MAC | 45 | 0.921× | 11 | 0% | 100% (16) |

**MRV observation:** median paired speedups are below 1 with every inference strategy despite positive median assignment reductions. The large reduction without inference (88.14%) coexists with a 0.446× speedup. MRV helps some instances, including the timeout case, but does not dominate the timing distribution. With FC, adding MRV is faster on only 3/45 puzzles.

**Propagation observation:** FC improves runtime on 42/44 BT-shared instances; MAC improves on 23/44. With MRV, either FC or MAC improves runtime on all 45 puzzles, even though the median assignment reduction is 0%. This illustrates that assignments alone omit substantial computation. Relative backtrack reductions apply only to the stated nonzero-baseline subsets, rather than all puzzles.

**FC versus MAC observation:** row-major MAC uses fewer assignments on the median matched puzzle (24.59% reduction) but is slower on every puzzle. With MRV, MAC is faster on 11/45, with median speedup 0.921×. Thus stronger propagation has an observed search-cost benefit without a consistent runtime benefit here.

**Explanations/hypotheses:** MRV repeatedly computes legal-domain information, while FC updates domains and MAC performs AC-3 work. Those operations can dominate short searches, making fewer search nodes an incomplete proxy for execution cost. FC may make MRV's domain computations cheaper even when assignments do not change. These mechanisms are consistent with the implementation and timings; operation-level profiling was not collected, so their individual cost contributions are hypotheses rather than measured causal decompositions. Comparisons control the ordering or inference factor as specified, within this implementation, dataset and timeout budget.

## Board size and constraint density

| N | BT | BT-MRV | BT-FC | BT-MRV-FC | BT-MAC | BT-MRV-MAC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 0.391 | 1.481 | 0.194 | 0.915 | 0.507 | 1.037 |
| 6 | 1.783 | 4.089 | 0.405 | 2.306 | 1.170 | 2.460 |
| 7 | 17.063 | 10.145 | 0.999 | 5.062 | 3.001 | 5.644 |

Entries are median solved-only milliseconds: n=15 per cell, except BT N=7 n=14. Every configuration's group median rises with board size; these are different puzzle samples, not repeated enlargement of one puzzle. The paired MRV-without-inference speedup is 0.171×, 0.451× and 0.717× for N=5,6,7 respectively. Even at N=7 its median is below 1 on the BT-shared solved set, although its solved-puzzle coverage is higher. BT-FC has the lowest median runtime at every size.

| Density category | BT | BT-MRV | BT-FC | BT-MRV-FC | BT-MAC | BT-MRV-MAC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Easy | 0.581 | 3.320 | 0.357 | 1.975 | 1.017 | 2.162 |
| Medium | 1.765 | 3.950 | 0.382 | 2.255 | 1.124 | 2.460 |
| Hard | 10.552 | 7.358 | 1.008 | 3.220 | 3.079 | 2.874 |

Entries pool sizes equally before timeout exclusion (15 puzzles/category, BT Hard n=14). Hard denotes fewer givens and inequalities, not independently measured difficulty. In this sample its median runtime is larger than the other categories for every configuration. MRV without inference has median speedups 0.152× (Easy), 0.451× (Medium), and 1.374× (Hard; n=14). This observed interaction should not be generalized to an independent difficulty scale. Size/density-specific runtime quartiles and search-cost medians are preserved in `by_size.csv`, `by_density.csv` and `by_size_density.csv`.

## Timeout case: futo-7-hard-01

This 7×7 puzzle has 12 givens and 34 inequalities. Use the existing 18 formal rows, without extending deadlines or rerunning any configuration.

| Configuration | Successful runs | Median successful runtime (ms) | Assignments | Backtracks |
| --- | ---: | ---: | ---: | ---: |
| BT | 0/3 | censored at 10 s each | 1,280,542–1,318,115 partial | 1,280,525–1,318,095 partial |
| BT-MRV | 3/3 | 11.962 | 53 | 4 |
| BT-FC | 3/3 | 201.151 | 38,893 | 18,989 |
| BT-MRV-FC | 3/3 | 5.693 | 53 | 1 |
| BT-MAC | 3/3 | 352.248 | 8,773 | 3,947 |
| BT-MRV-MAC | 3/3 | 6.084 | 49 | 0 |

BT measured durations are 10.000010833–10.000011875 seconds; slight overshoot reflects cooperative checking. These are not completed BT runtimes, so neither exact BT speedups nor final BT counter reductions can be calculated. The censored partial counters are not estimates of total solution cost. All five alternatives solve, and BT-MRV-FC has the shortest successful median. On this one matched solved puzzle, FC→MRV-FC gives 35.33× speedup, MAC→MRV-MAC gives 57.90×, while MRV-FC→MRV-MAC gives 0.936×. MAC reduces assignments relative to FC by about 77.44% but is about 1.75× slower. This instance shows how ordering can prevent a large search without making MRV uniformly faster across the dataset. No claim about why this puzzle is exceptional follows from clue counts alone.

## Artifacts and figure interpretation

`results/analysis/` contains eight CSVs: `instances`, `summary`, `by_size`, `by_density`, `by_size_density`, `paired_instances`, `paired_summary`, and `timeout_case`, plus `integrity.json`. Empty fields represent unavailable solved-only metrics or undefined relative reductions, never zero. CSV ratios and rates are fractions; the tables above convert them to percentages or milliseconds for readability.

`figures/` contains five figures, each in vector PDF with embedded TrueType fonts and 300 dpi PNG:

1. `figure1_runtime`: solved per-puzzle median runtime by board size/configuration, log seconds.
2. `figure2_assignments`: solved assignment counts by board size/configuration, log counts.
3. `figure3_backtracks`: solved backtracks by board size/configuration, symmetric log counts with a linear 0–1 region and zero retained.
4. `figure4_density`: runtime, assignments and backtracks by density category, pooling board sizes.
5. `figure5_timeout`: all six configurations for the timeout puzzle; solved medians with repetition min/max, and timeout triangles with partial counters.

Figures 1–4 show boxplot medians, Q1–Q3, whiskers to the furthest observations within 1.5 IQR, and outlier dots; they describe variation across puzzles. Timeout counts and solved sample sizes are explicit in captions and tables. Figure 5 displays censored observations separately; overlapping timeout markers can visually coincide. Configuration names and colors are consistent across figures. No zeros are replaced or silently dropped for log plotting.

Reproduce with the README commands. Numerical tables use only the Python standard library; Matplotlib renders figures. `requirements-analysis-lock.txt` records the complete plotting environment package versions used on Python 3.14.7/macOS arm64. Rendering/font details may vary across platforms; numerical outputs should reproduce exactly from the same input CSV. PDF creation timestamps are suppressed; byte-identical figure rendering across platforms is not promised.

## Validity, research answer and future work

Within these 45 generated instances, fixed row-major FC offers the strongest overall runtime result, while MRV and stronger propagation substantially reduce search. The effect depends on both the other algorithm factor and the puzzle: ordering rescues the BT timeout case, while its overhead usually outweighs search savings in smaller/easier-to-search cases. Search cost and runtime must both be reported to answer the original efficiency question.

Limitations include five puzzles per size/density cell, a restricted permuted cyclic-Latin-square family, uniqueness/budget-based acceptance and potential symmetry-equivalent instances. The density categories change both clue types and are not validated difficulty scores. Forty-five puzzle IDs are the experimental units but need not be independent draws from a broad puzzle population. Timing uses one Apple M5 Pro machine, Python 3.14.7 and the pinned AIMA variant, without affinity, warmup or controlled background load; submillisecond measurements are particularly susceptible to overhead. Three repetitions do not characterize all timing variability. Counter repeatability does not establish timing repeatability. Pairwise all-solved selection excludes the most adverse BT instance, biasing BT runtime comparisons toward its solvable subset; solve rates provide necessary complementary evidence. Cooperative timeouts provide partial work, with no complete baseline cost for the censored case. Assignments/backtracks omit propagation work, conflict-rejected values and ordering computation; they are implementation-specific metrics, not comparable abstract operations. There is no operation-level profiling, uncertainty estimation or significance test, and no support here for universal algorithm rankings.

Future separately identified experiments could expand sizes and sample counts, sample more diverse Latin-square families, measure empirical difficulty independently of density, vary givens and inequalities separately, compare ordering/propagation implementations and profile their operation costs, or repeat timing across machines and controlled execution conditions. Longer deadlines or initial propagation would require a new protocol and results directory. Preserve this experiment as frozen evidence. The final LaTeX report remains future work.
