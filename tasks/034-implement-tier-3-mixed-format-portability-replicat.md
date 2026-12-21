---
id: "034"
title: "Implement Tier 3 mixed-format portability replication harness and manuscript"
type: "feature"
status: "done"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Implement Tier 3 mixed-format portability replication harness and manuscript

## Description
Build the deterministic mixed CSV/Parquet dataset generator, independent expected-output oracle, 4 GB capped portability runner, reproduction script, and operator walkthrough required by the Tier 3 IJSEKE manuscript; measure all results and author the complete Tier 3 manuscript from the measured JSON.

## Acceptance Criteria
- [x] Deterministic mixed-format dataset generator produces customers CSV, orders CSV, and line_items Parquet with stable SHA-256 digests
- [x] Independent Python oracle computes expected outputs and runner verifies every workload output artifact
- [x] Portability study runs representative CSV, Parquet, and cross-format join workloads under a 4 GB container cap with isolated-process RSS sampling
- [x] Metadata-first schema and profile payload footprint measured for every source file
- [x] Failure recovery probes and operator walkthrough notes documented from actual commands
- [x] Measured results exported to `benchmarks/results/portability_benchmarks.json` and `benchmarks/results/portability_expected_outputs.json`
- [x] Tier 3 manuscript (main.tex, sections, tables, figures, references.bib) compiles and passes strict anti-slop analysis
- [x] Unit and CLI tests pass inside an isolated container
- [x] Paper README, tier3 README, shared README, repository README, and source listing updated

## Context / Notes
- Evidence files: `benchmarks/results/portability_benchmarks.json`, `benchmarks/results/portability_expected_outputs.json`.
- Container cap: `--memory=4g --cpus=2`; DuckDB memory ceiling 256 MB; per-workload isolated child process with 4096 MB monitor cap.
- No live model credentials required; deterministic replay gateway drives the real runtime and tools.
- Target venue: International Journal of Software Engineering and Knowledge Engineering (World Scientific), Scopus Q3; fallback IET Software (Scopus Q2).
