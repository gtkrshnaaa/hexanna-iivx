---
id: "039"
title: "Scale Tier 3 mixed-format portability study to exercise out-of-core spill"
type: "feature"
status: "done"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Scale Tier 3 mixed-format portability study to exercise out-of-core spill

## Description
Scale the deterministic mixed CSV/Parquet dataset and add tight-memory portability conditions so the Tier 3 study produces measured non-zero disk spill under the 4 GB container cap, while preserving independent oracle verification and the reproduction package.

## Acceptance Criteria
- [x] Portability runner supports a larger mixed-format dataset and memory-limit comparison (baseline vs tight memory)
- [x] At least one measured workload triggers non-zero DuckDB disk spill inside the 4 GB container cap
- [x] All workload outputs remain verified against the independent Python oracle and expected-output digests
- [x] Reproduction script and operator walkthrough updated and rerun successfully
- [x] Tier 3 tables, figures, abstract, setup, results, limits, conclusion, README, and walkthrough updated from measured JSON
- [x] Tier 3 manuscript compiles cleanly and passes strict anti-slop analysis
- [x] Unit tests pass inside an isolated container
- [x] Source listing regenerated and changes committed
