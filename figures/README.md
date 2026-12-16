# Research figures

Reproduce all five PDF/300 dpi PNG pairs from the repository root:

```bash
MPLCONFIGDIR=/tmp/futoshiki-mpl PYTHONPATH=src python -m futoshiki.analysis
```

Install `requirements.txt` first. See `docs/results-analysis.md` for figure definitions, solved-only samples, timeout treatment and statistical methods. Figure 3 and the backtrack panels of Figures 4–5 retain zeros on a symmetric log axis (linear from 0 to 1); runtime and assignments use log axes. PDFs are intended for LaTeX inclusion. All plots derive from the existing formal CSV and do not rerun solvers.
