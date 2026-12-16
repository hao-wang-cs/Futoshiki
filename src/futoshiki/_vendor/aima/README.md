# AIMA Python source record

- Source: [aimacode/aima-python](https://github.com/aimacode/aima-python).
- Version: exact Git revision `f2b817e70b5f52dbb1cdc35cf5aff209779ead77` (not a release tag).
- Upstream files: [aima/csp.py](https://github.com/aimacode/aima-python/blob/f2b817e70b5f52dbb1cdc35cf5aff209779ead77/aima/csp.py) and [aima/utils.py](https://github.com/aimacode/aima-python/blob/f2b817e70b5f52dbb1cdc35cf5aff209779ead77/aima/utils.py).
- License: MIT, copyright (c) 2016 aima-python contributors. The complete upstream notice is preserved in [LICENSE](LICENSE).
- Included definitions from `csp.py`: complete `CSP` class, `first_unassigned_variable`, `unordered_domain_values`, `no_inference`, `backtracking_search`, `ArcQueue`, `no_arc_heuristic`, `AC3`, `revise`, `mrv`, `num_legal_values`, `forward_checking`, and `mac`. `count` and `first` are from `utils.py`.

## Local modifications

Phase 1 & 2 combined selected definitions in one module, omitted unused imports/definitions, removed `CSP`'s `search.Problem` inheritance and `super().__init__(())`, and replaced the module docstring with an attribution pointer. Initializer files and this record are local additions. The omitted superclass sets general-search attributes unused by CSP backtracking; this subset is not intended for AIMA's general search interface.

Phase 3 adds these changes to the same pinned revision:

- `mrv`: replace `argmin_random_tie` with stable Python `min`. Input variables are row-major, so equal scores select the first row-major variable; there is no random selection or degree tie-break.
- `num_legal_values`: count choices with zero assignment conflicts instead of using the original current-domain-length shortcut. AIMA `suppose` initializes `curr_domains` even with no inference; the shortcut would then count values conflicting with assigned peers. This change keeps MRV meaningful for all three inference settings. FC/MAC domain pruning is still used through `choices`.
- `AC3`: default `arc_heuristic` is `no_arc_heuristic` rather than `dom_j_up`. The retained upstream `ArcQueue` provides deterministic insertion ordering without `SortedSet`.
- `mac`: default propagation function is AIMA `AC3` rather than `AC3b`. The MAC body and the AC-3/revision bodies are otherwise unchanged. `forward_checking` is unchanged. No initial AC pass is added.
- `CSP.__init__`: initialize `nbacktracks = 0`. Existing `nassigns` and `assign` semantics are unchanged.
- `backtracking_search`: accept optional `check_timeout`; call it on recursive entry, before trying each candidate, before returning an exhausted state, and after search/goal assertion. Increment `nbacktracks` once immediately before an exhausted state returns `None`. Includes an exhausted root; excludes individual inference failures and frames interrupted by timeout. The remaining search logic is unchanged.

The local solver sorts current domain values before every value loop, because AIMA restoration appends values and can alter their order. It also wraps each fresh CSP's constraint relation with a deadline check, so MRV/conflict checks and FC/AC-3 propagation are interruptible without rewriting those algorithms. Timing, status handling, independent validation and fresh-state construction live outside the vendored module. See [measurement definitions](../../../../docs/experimental-design.md).

The subset uses only Python's standard library. The full upstream package has extra dependencies (including `sortedcontainers`) unnecessary here. Python 3.9+ is the local syntax target; execution has been verified on Python 3.14.7 only. The MIT notice is unchanged.

## Phase 4 MRV audit

The Phase 3 correction above is retained without further vendored changes. In a blank 3×3 puzzle, after assigning `(0,0)=1` and `(1,2)=2`, no-inference `suppose` leaves three stored choices for both `(0,1)` and `(0,2)`. Their actual legal sets are `{2,3}` and `{3}`, respectively. The upstream domain-length shortcut would choose `(0,1)` by the local row-major tie-break; the corrected MRV chooses `(0,2)`. The new regression test checks this case for no inference and FC; MAC propagates further, making `(0,1)` singleton too, and correctly selects that first singleton. The preexisting test also checks legal counts after domain initialization. No change to the six configurations, CSP representation, inference or measurement protocol was necessary.
