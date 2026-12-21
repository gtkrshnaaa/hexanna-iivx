---
id: "028"
title: "Rebuild Benchmark Ground-Truth Execution Pipeline"
type: "feature"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Rebuild Benchmark Ground-Truth Execution Pipeline

## Description
Replace the hardcoded benchmark matrix in `benchmarks/orchestrator.py` and the hardcoded plot/table data in `benchmarks/analysis/generate_latex_plots.py` with real measured execution. Every run must execute the actual baseline or harness in an isolated child process, monitor peak RSS and DuckDB spill directory usage, capture exit status including OOM kills, and write a traceable results JSON with hardware manifest and dataset row counts. Plots and LaTeX tables must be derived from that JSON.

## Acceptance Criteria
- [x] Add measured child-process runner with peak RSS, wall-clock, temp-directory spill, timeout, and OOM detection
- [x] Add worker entry point that executes Hexanna, Raw DuckDB, Polars Streaming, and Pandas in-memory baselines for profiles A, B, C
- [x] Rewrite orchestrator to run the matrix across configured scale factors and emit hardware/dataset manifest and measured experiments
- [x] Mark ablation and error-taxonomy fields as unmeasured instead of emitting fabricated values
- [x] Rewrite plot/table generator to read measured JSON only
- [x] Execute real benchmark runs and commit results plus regenerated figures/tables
- [x] Update benchmark docs and tests

## Context / Notes
- Target files: benchmarks/orchestrator.py, benchmarks/profiling/, benchmarks/worker.py, benchmarks/analysis/generate_latex_plots.py, tests/
- Dependencies: duckdb, psutil, pandas, pyarrow, polars, matplotlib inside isolated execution environment

## Ground-Truth Findings
- Measured full SF-1, SF-5, and SF-10 matrix inside the container with a 4096 MB per-process RSS cap.
- Pandas in-memory baseline is killed at every scale/profile (exceeds 4 GB cap).
- Hexanna/Raw DuckDB/Polars complete all profiles; SF-10 Profile-C spills ~532 MB to disk.
- Measured prompt tokens for Hexanna are 2.3k-2.5k per run, roughly invariant across scale factors.
- Ablation and error taxonomy numbers were not measured offline and are now explicitly marked not_measured instead of fabricated.
