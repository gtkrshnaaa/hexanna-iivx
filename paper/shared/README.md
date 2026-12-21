# Shared Research Assets

This directory documents evidence shared across the three manuscript tiers. It contains no duplicated manuscript prose.

## Evidence of Record

| Asset | Path | Producer |
|-------|------|----------|
| Measured benchmark JSON | `benchmarks/results/comprehensive_benchmarks.json` | `benchmarks/orchestrator.py` (repeated-trial aggregates) |
| Isolated benchmark worker | `benchmarks/worker.py` | Executed once per system/profile/scale cell |
| Process monitor | `benchmarks/profiling/process_runner.py` | Samples peak RSS and temp-directory spill |
| Regenerated plots | `paper/tier1-jss/figures/*.pdf` | `benchmarks/analysis/generate_latex_plots.py` |
| Regenerated tables | `paper/tier1-jss/tables/*.tex` | `benchmarks/analysis/generate_latex_plots.py` |
| Reference corpus | `reference/q1/`, `reference/q2/`, `reference/q3/` | `reference/README.md` manifest |
| Measured reliability JSON | `benchmarks/results/reliability_benchmarks.json` | `benchmarks/reliability/run_reliability_study.py` |
| Measured portability JSON and oracle | `benchmarks/results/portability_benchmarks.json`, `benchmarks/results/portability_expected_outputs.json` | `benchmarks/portability/runner.py` and `scripts/sh/reproduce_tier3.sh` |
| Tier 2 regenerated plots and tables | `paper/tier2-ase/figures/*.pdf`, `paper/tier2-ase/tables/*.tex` | `benchmarks/analysis/generate_tier2_assets.py` |
| Tier 3 regenerated plots and tables | `paper/tier3-ijseke/figures/*.pdf`, `paper/tier3-ijseke/tables/*.tex` | `benchmarks/analysis/generate_tier3_assets.py` |

## Measurement Contract

- Every benchmark cell executes in a fresh child process; Tier 1 repeats each cell three times.
- Peak RSS is sampled at 10 ms intervals and cells exceeding the configured memory cap are killed and recorded as `OOM_KILLED`.
- Disk spill is the peak size of the per-cell DuckDB temp directory.
- Tier 1 ablation and error-taxonomy fields remain `not_measured`; Tier 2 reports measured fault-injection recovery with deterministic replay profiles and live OpenCode Go models; Tier 3 verifies every portability output against an independent Python oracle.

## Tier Boundaries

- Tier 1 reports the measured scale matrix and architecture.
- Tier 2 requires a new fault-injection experiment and does not reuse Tier 1 performance tables as its primary evidence.
- Tier 3 reports the 4 GB mixed-format portability and replication study with deterministic dataset generation, expected-output digests, and operator walkthrough notes.
