---
id: "038"
title: "Strengthen Tier 1 benchmark with repeated trials and statistical uncertainty"
type: "feature"
status: "done"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Strengthen Tier 1 benchmark with repeated trials and statistical uncertainty

## Description
Extend the TPC-H benchmark orchestrator to repeat every measured cell multiple times, report mean, standard deviation, and 95% confidence intervals, regenerate publication plots/tables with uncertainty, and reconcile the Tier 1 JSS manuscript and README with the repeated-trial evidence.

## Acceptance Criteria
- [x] Orchestrator supports `--repetitions` and records per-run records plus per-cell aggregate statistics
- [x] Benchmark executes 3 repetitions of the 36-cell matrix inside an isolated container with 50% host resource cap
- [x] Aggregates report runs, statuses, RSS mean/std/CI, latency mean/std/95% CI, and spill maxima
- [x] Plots include latency uncertainty and tables report repeated-trial means with variability
- [x] Tier 1 abstract, setup, results, threats, conclusion, README, and response letter updated from repeated-trial JSON
- [x] Tier 1 manuscript compiles cleanly and passes strict anti-slop analysis
- [x] Unit tests pass inside an isolated container
- [x] Source listing regenerated and changes committed

## Context / Notes
- Benchmark command: `benchmarks/orchestrator.py --scales 1,5,10 --repetitions 3` inside Docker with 4,500 MB and 4 CPU caps.
- Existing datasets are cached under `benchmarks/data/sf1`, `sf5`, `sf10`; no regeneration required.
- `aggregates` in JSON reports per-cell mean/std/95% t-based CI across repetitions.
