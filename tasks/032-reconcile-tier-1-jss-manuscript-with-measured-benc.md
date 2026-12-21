---
id: "032"
title: "Reconcile Tier 1 JSS manuscript with measured benchmark evidence"
type: "docs"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Docs] Reconcile Tier 1 JSS manuscript with measured benchmark evidence

## Description
Replace pre-measurement figures and unmeasured claims in `paper/tier1-jss/` with values derived from `benchmarks/results/comprehensive_benchmarks.json`, align architecture and policy descriptions with the implemented harness, update hardware and protocol sections, and add explicit companion-paper cross-references.

## Acceptance Criteria
- [x] Abstract, introduction, architecture, setup, results, conclusion use measured JSON values only
- [x] Hardware, scale-factor sizes, and measurement protocol match recorded metadata
- [x] Circuit-breaker constants and metadata protocol description match source code
- [x] Ablation and error-taxonomy status reported as `not_measured` with Tier 2 companion pointer
- [x] Cross-references to companion Tier 2 and Tier 3 manuscripts added and bibliography updated
- [x] Response letter and paper README reconciled with measured evidence
- [x] Manuscript structure tests pass and LaTeX assets remain consistent

## Context / Notes
- Evidence: `benchmarks/results/comprehensive_benchmarks.json` (36 measured cells; 27 success, 9 OOM_KILLED).
- No live LLM calls were made for the Tier 1 matrix; the deterministic scripted gateway is described explicitly.
- Tier 2 owns fault-injection recovery metrics; Tier 3 owns 4 GB portability replication.
