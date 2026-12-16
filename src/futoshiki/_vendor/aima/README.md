# AIMA Python source record

- Source: [aimacode/aima-python](https://github.com/aimacode/aima-python).
- Version: exact Git revision `f2b817e70b5f52dbb1cdc35cf5aff209779ead77` (not a release tag).
- Upstream files: [aima/csp.py](https://github.com/aimacode/aima-python/blob/f2b817e70b5f52dbb1cdc35cf5aff209779ead77/aima/csp.py) and [aima/utils.py](https://github.com/aimacode/aima-python/blob/f2b817e70b5f52dbb1cdc35cf5aff209779ead77/aima/utils.py).
- License: MIT, copyright (c) 2016 aima-python contributors. The complete upstream notice is preserved in [LICENSE](LICENSE).
- Included code: the complete `CSP` class, `first_unassigned_variable`, `unordered_domain_values`, `no_inference`, and `backtracking_search` from `aima/csp.py`; `count` and `first` from `aima/utils.py`.

Local modifications: combine the selected definitions in one module, omit unused module imports and all other definitions, remove `CSP`'s `search.Problem` inheritance and its `super().__init__(())` call, and replace the module docstring with an attribution pointer. Package initializer files and this record are local additions. The retained algorithm and method bodies are otherwise unchanged. The omitted superclass initialization sets general-search attributes that backtracking does not use; this subset is intended for CSP backtracking, not the general AIMA search interface.

The subset uses only Python's standard library. The full upstream package has additional dependencies, including `sortedcontainers` in its CSP module; these are unnecessary for the retained baseline code. The full upstream package currently targets Python 3.11+, while this limited subset and the local solver retain the project's Python 3.9+ syntax target. Local execution was verified on Python 3.14.7 only.

The local solver supplies an ascending value-order function because upstream domain restoration appends values and can change their order. Backtracking itself is reused without changes. No MRV, FC, MAC, or benchmark implementation is included in this phase.
