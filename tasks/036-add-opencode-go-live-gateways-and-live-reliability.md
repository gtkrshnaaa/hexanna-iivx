---
id: "036"
title: "Add OpenCode Go live gateways and live reliability benchmark harness"
type: "feature"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Feature] Add OpenCode Go live gateways and live reliability benchmark harness

## Description
Add protocol-aware gateways for the two active OpenCode Go models (DeepSeek V4.1 Flash over OpenAI Chat Completions and Claude Haiku 5.5 over Anthropic Messages), validate them with local contract tests and live smoke tests, and build the live fault-injection reliability harness used for the Tier 2 revision.

## Acceptance Criteria
- [ ] `AnthropicGateway` converts OpenAI-style messages/tools to Anthropic Messages payloads and parses text, tool_use, and usage
- [ ] Gateway factory routes Claude models to Anthropic Messages and OpenAI-compatible models to OpenAIGateway
- [ ] Unit tests use a real local HTTP server and cover payload conversion, merged tool results, retry failure, and routing
- [ ] Live smoke tests pass for both OpenCode Go models for chat completion and tool calling
- [ ] Live fault-injection harness runs real runtime and DuckDB tools with forced initial fault and live repair turns
- [ ] Live study records recovery, semantic verification, token usage, estimated cost, latency, and breaker behavior
- [ ] Unit tests and live smoke tests pass inside an isolated container without committing credentials
- [ ] Source listing regenerated and documentation updated
- [ ] Docker resources cleaned after completion

## Context / Notes
- Models: `deepseek-v4.1-flash` (OpenAI-compatible endpoint) and `claude-haiku-5-5` (Anthropic Messages endpoint).
- Credentials are injected through runtime environment only; never written to repository or evidence.
- Live OpenAI-compatible base URL: `https://opencode.ai/inference/go/openai/v1`.
- Live Anthropic Messages base URL: `https://opencode.ai/inference/go/anthropic/v1`.
