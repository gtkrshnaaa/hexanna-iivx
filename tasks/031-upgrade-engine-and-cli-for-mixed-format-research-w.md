---
id: "031"
title: "Upgrade engine and CLI for mixed-format research workloads"
type: "feature"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Upgrade Engine and CLI for Mixed-Format Research Workloads

## Description
Make the embedded DuckDB adapter handle explicit Parquet, CSV, TSV, and JSON readers with safe identifier quoting, and add a `hexanna doctor` capability report plus memory-limit flags on headless inspection commands. This supports the Tier 3 mixed-format portability study and gives operators a deterministic pre-flight check on constrained laptops.

## Acceptance Criteria
- [x] DuckDBAdapter resolves Parquet, CSV, TSV, and JSON reader expressions and rejects unsupported extensions with a domain error
- [x] Metadata inspection and profile sketches work on CSV inputs, quoted column names, and mixed CSV/Parquet joins
- [x] Add `hexanna doctor [--json]` reporting runtime, DuckDB, hardware, memory ceiling, temp-directory writability, format support, and credential presence without leaking secret values
- [x] Add `--max-memory` flags to `inspect` and `profile` commands
- [x] Add unit and CLI tests for CSV, mixed-format joins, unsupported formats, and doctor output
- [x] Update README command reference and run the full test suite green in an isolated container

## Context / Notes
- Research need: Tier 3 RQ2 requires mixed CSV/Parquet evaluation under bounded memory.
- No external model calls are required for these commands.
