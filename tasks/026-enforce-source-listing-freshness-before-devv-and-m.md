---
id: "026"
title: "Enforce source listing freshness before devv and main pushes"
type: "feature"
status: "in-progress"
created_at: "2026-12-12"
updated_at: "2026-12-12"
---

# [Feature] Enforce source listing freshness before devv and main pushes

## Description
Enforce a repository-wide rule that `docs/listing/listing.txt` is regenerated and committed before any push to `devv` or `main`. Add a local pre-push guard, a remote CI verification job, and a contributor policy that documents the workflow.

## Acceptance Criteria
- [ ] Add `--check` mode to `scripts/sh/list_sources.sh` that verifies the committed listing without modifying the worktree.
- [ ] Add `.githooks/pre-push` that blocks pushes to `devv` or `main` when the listing is stale, missing, or not part of the pushed commit.
- [ ] Add `scripts/sh/install_git_hooks.sh` to activate the repository hooks with `core.hooksPath`.
- [ ] Add `.github/workflows/source-listing.yml` to verify the listing on pushes and pull requests targeting `devv` and `main`.
- [ ] Document the mandatory workflow in `AGENTS.md`, `CONTRIBUTING.md`, and `README.md`.
- [ ] Include `.githooks/`, `.github/`, `AGENTS.md`, and `CONTRIBUTING.md` in the generated listing.
- [ ] Verify `bash -n`, `--check` pass and fail behavior, and the pre-push hook with a protected and unprotected ref.

## Context / Notes
- Target files: `scripts/sh/list_sources.sh`, `.githooks/pre-push`, `scripts/sh/install_git_hooks.sh`, `.github/workflows/source-listing.yml`, `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, `docs/listing/listing.txt`
- Dependencies: Bash, Git, standard POSIX text utilities
