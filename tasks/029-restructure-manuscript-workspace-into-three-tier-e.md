---
id: "029"
title: "Restructure manuscript workspace into three tier editions"
type: "feature"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Restructure Manuscript Workspace Into Three Tier Editions

## Description
Split the single-manuscript `paper/` tree into a tiered publication workspace: `paper/tier1-jss/` for the Q1 Journal of Systems and Software manuscript, with scaffolded `paper/tier2-ase/` (Q2) and `paper/tier3-ijseke/` (Q3) working directories, plus `paper/shared/` describing shared measured evidence and the tier matrix. Update generation defaults, documentation paths, and tests to match the new layout.

## Acceptance Criteria
- [x] Move the existing manuscript (main.tex, main.pdf, sections, tables, figures, references.bib, Makefile, response letter) into paper/tier1-jss/
- [x] Add paper/README.md tier matrix and paper/shared/README.md shared evidence contract
- [x] Scaffold paper/tier2-ase/README.md and paper/tier3-ijseke/README.md with working titles, RQs, venues, and required new evidence
- [x] Update benchmark generator defaults and run script to target paper/tier1-jss figures and tables
- [x] Update README.md and docs/cookbook.md path references
- [x] Add manuscript structure test verifying LaTeX inputs resolve
- [x] Run full test suite green in isolated container

## Context / Notes
- Target files: paper/**, benchmarks/analysis/generate_latex_plots.py, benchmarks/run_benchmarks.sh, README.md, docs/cookbook.md, tests/
- Tier 1 venue: Journal of Systems and Software (Q1, SJR 2025 0.95)
- Tier 2 venue: Automated Software Engineering (Q2, SJR 2025 0.795)
- Tier 3 venue: IJSEKE (Q3, SJR 2025 0.281)
- Prose in tier1 sections still cites pre-measurement numbers; reconciliation is tracked in task 032.
