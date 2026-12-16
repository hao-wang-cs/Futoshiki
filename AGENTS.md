# Project rules

- Keep the project focused on the research question: the effect of variable ordering and constraint propagation on Futoshiki solving efficiency.
- Use Python and reuse AIMA Python CSP algorithms where practical. Preserve upstream license notices and record the exact upstream revision and any modifications.
- Model all row, column, given-value and neighboring-cell inequality constraints correctly. Validate solutions independently of the solver.
- Compare all configurations on the same puzzle instances with fixed, documented value ordering, tie-breaking rules, timeout and measurement definitions.
- Use fresh CSP state for every run. Record random seeds, puzzle identifiers, environment information and algorithm settings.
- Do not label constraint density as verified difficulty or claim unique solutions unless checked independently.
- Never fabricate experimental data or claim results before running the experiments. Preserve raw data, including failed and timed-out runs.
- Keep implementation readable and limited to the research scope; do not add a GUI, web application or unrelated features.
- Add correctness tests for new solver and validation behavior and update the README when commands or dependencies change.
- Document AI assistance and external code sources accurately. Do not include credentials or private information in the repository.
