---
id: "037"
title: "Run live Tier 2 reliability benchmark for OpenCode Go models and update manuscript"
type: "feature"
status: "done"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Run live Tier 2 reliability benchmark for OpenCode Go models and update manuscript

## Description
Execute the 48-episode live fault-injection benchmark on DeepSeek V4.1 Flash and Claude Haiku 5.5 through OpenCode Go, store the measured live results, rename replay profiles to neutral baseline names, and revise the Tier 2 manuscript, tables, figures, and documentation with live comparator evidence.

## Acceptance Criteria
- [x] Live study completes 48 episodes (2 models x 4 fault classes x 6 scenarios) and exports measured JSON
- [x] Replay profiles renamed to Conservative Replay and Optimistic Replay and replay JSON regenerated
- [x] Tier 2 tables and figures include live overall, per-class, and cost/token evidence
- [x] Tier 2 manuscript abstract, introduction, setup, results, threats, conclusion, and README updated from measured JSON
- [x] Tier 2 manuscript compiles cleanly and passes strict anti-slop analysis
- [x] Unit tests pass inside an isolated container
- [x] Source listing regenerated and changes committed

## Context / Notes
- Live models: `deepseek-v4.1-flash` (OpenAI Chat Completions) and `claude-haiku-5-5` (Anthropic Messages) through OpenCode Go.
- Live JSON: `benchmarks/results/reliability_live_benchmarks.json`; replay JSON: `benchmarks/results/reliability_benchmarks.json`.
- Credentials remain runtime-only in `/tmp/opencode/opencode-go.env`; never committed.
