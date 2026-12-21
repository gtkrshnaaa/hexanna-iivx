---
id: "033"
title: "Implement Tier 2 fault-injection reliability harness and manuscript"
type: "feature"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Implement Tier 2 fault-injection reliability harness and manuscript

## Description
Build the deterministic fault-injection and replay infrastructure required by the Tier 2 Automated Software Engineering manuscript, measure error-taxonomy recovery and circuit-breaker trips, and author the complete Tier 2 manuscript from measured JSON.

## Acceptance Criteria
- [ ] Structured error diagnostics classify syntax, schema, type, empty-result, resource, and unknown faults and are attached by the tool dispatcher
- [ ] Deterministic replay gateway and `hexanna replay` CLI command execute recorded tool-call traces through the real runtime and tools
- [ ] Seeded fault-injection harness produces reproducible failure episodes for two documented replay model profiles across syntax, schema, type, and empty-result classes
- [ ] Circuit-breaker trip matrix measures cyclic identical calls, consecutive errors, and API-call caps against the real runtime
- [ ] Measured results exported to `benchmarks/results/reliability_benchmarks.json` and all quoted manuscript numbers derive from it
- [ ] Tier 2 manuscript (main.tex, sections, tables, figures, references.bib) compiles and passes strict anti-slop analysis
- [ ] Unit and CLI tests pass inside an isolated container
- [ ] Paper README, tier2 README, repository README, and source listing updated

## Context / Notes
- Evidence file: `benchmarks/results/reliability_benchmarks.json`.
- No live model credentials are required; model profiles use a documented deterministic replay corpus and are reported as replay profiles rather than live model measurements.
- Target venue: Automated Software Engineering (Springer), Scopus Q2.
