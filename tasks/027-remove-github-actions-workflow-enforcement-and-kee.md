---
id: "027"
title: "Remove GitHub Actions workflow enforcement and keep listing gate local"
type: "fix"
status: "in-progress"
created_at: "2026-12-12"
updated_at: "2026-12-12"
---

# [Fix] Remove GitHub Actions workflow enforcement and keep listing gate local

## Description
Remove the GitHub Actions workflow added for source listing verification. Keep the source listing gate fully local through the pre-push hook, the installer, and the local `--check` command. Remove all active documentation and scripts that reference remote CI.

## Acceptance Criteria
- [ ] Delete `.github/` and the source listing workflow file.
- [ ] Remove remote CI and branch protection references from `AGENTS.md`, `CONTRIBUTING.md`, and `README.md`.
- [ ] Remove `.github/` from the source listing generator.
- [ ] Regenerate `docs/listing/listing.txt` without any GitHub Actions content.
- [ ] Keep the local pre-push hook and installer as the only enforcement mechanism.
- [ ] Verify `--check`, `bash -n`, and local hook pass/fail behavior.
- [ ] Push the corrected `devv` and `main` branches.

## Context / Notes
- Target files: `.github/`, `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, `scripts/sh/list_sources.sh`, `docs/listing/listing.txt`
- Constraint: No GitHub Actions, no remote CI, no `gh workflow` usage. All verification runs locally.
