# Shared Research Assets

This directory documents evidence shared across the three manuscript tiers. It contains no duplicated manuscript prose.

## Evidence of Record

| Asset | Path | Producer |
|-------|------|----------|
| Measured benchmark JSON | `benchmarks/results/comprehensive_benchmarks.json` | `benchmarks/orchestrator.py` |
| Isolated benchmark worker | `benchmarks/worker.py` | Executed once per system/profile/scale cell |
| Process monitor | `benchmarks/profiling/process_runner.py` | Samples peak RSS and temp-directory spill |
| Regenerated plots | `paper/tier1-jss/figures/*.pdf` | `benchmarks/analysis/generate_latex_plots.py` |
| Regenerated tables | `paper/tier1-jss/tables/*.tex` | `benchmarks/analysis/generate_latex_plots.py` |
| Reference corpus | `reference/q1/`, `reference/q2/`, `reference/q3/` | `reference/README.md` manifest |

## Measurement Contract

- Every benchmark cell executes in a fresh child process.
- Peak RSS is sampled at 10 ms intervals and cells exceeding the configured memory cap are killed and recorded as `OOM_KILLED`.
- Disk spill is the peak size of the per-cell DuckDB temp directory.
- Ablation and error-taxonomy metrics are marked `not_measured` until the live fault-injection harness exists; offline simulated gateways are not accepted as accuracy evidence.

## Tier Boundaries

- Tier 1 reports the measured scale matrix and architecture.
- Tier 2 requires a new fault-injection experiment and does not reuse Tier 1 performance tables as its primary evidence.
- Tier 3 requires a portability and replication study on constrained hardware with its own protocol and artifact package.
