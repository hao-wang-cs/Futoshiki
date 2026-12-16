# References and software attribution

## Starting points

- Russell, S. J., and Norvig, P. (2021). *Artificial Intelligence: A Modern Approach*, 4th ed.
- Mackworth, A. K. (1977). Consistency in networks of relations. *Artificial Intelligence*, 8(1), 99–118.
- Haralick, R. M., and Elliott, G. L. (1980). Increasing tree search efficiency for constraint satisfaction problems. *Artificial Intelligence*, 14(3), 263–313.
- AIMA Python: https://github.com/aimacode/aima-python

These are starting references, not the complete literature review. Import and verify the relevant papers from the existing literature review before final submission.

## Software record

AIMA Python is vendored as a minimal CSP subset at revision `f2b817e70b5f52dbb1cdc35cf5aff209779ead77`. It includes the `CSP` class and backtracking, MRV, Forward Checking, MAC and AC-3 functions from `aima/csp.py`, plus two helpers from `aima/utils.py`. It is licensed under the MIT license, copyright (c) 2016 aima-python contributors. See the [complete source and modification record](../src/futoshiki/_vendor/aima/README.md) and [preserved license](../src/futoshiki/_vendor/aima/LICENSE). The subset requires no third-party dependencies.

## AI assistance

Generative AI assisted with initial project scaffolding and documentation, and with Phase 1 & 2 AIMA integration, puzzle loading, CSP modeling, baseline solver, independent validator, correctness tests and usage documentation. AI also assisted Phase 3 configuration integration, deterministic MRV adaptations, metric/deadline instrumentation, tests and documentation. Search and propagation algorithms are attributed upstream code with local modifications recorded. No experimental results or literature-review findings were generated during these phases; Phase 3 example runs were correctness checks only.

In Phase 4, Codex assisted with the seeded generator, independent bounded uniqueness enumerator, feasibility pilot, dataset production and audit, MRV regression audit, tests and documentation. Pilot yields and dataset checks were obtained by executing the code; they are not results of the planned six-configuration runtime comparison. No formal benchmark results were generated.
