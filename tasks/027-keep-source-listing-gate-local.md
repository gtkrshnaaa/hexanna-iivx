---
id: "027"
title: "Keep source listing gate local"
type: "fix"
status: "done"
created_at: "2026-12-12"
updated_at: "2026-12-12"
---

# [Fix] Keep source listing gate local

## Description
Remove remote automation from the source listing gate. Keep verification fully local through the pre-push hook, the installer, and the local `--check` command. Remove all active documentation and scripts that reference remote checks.

## Acceptance Criteria
- [x] Remove remote automation files from the repository.
- [x] Remove remote automation references from `AGENTS.md`, `CONTRIBUTING.md`, and `README.md`.
- [x] Remove remote automation inclusion from the source listing generator.
- [x] Regenerate `docs/listing/listing.txt` without remote automation content.
- [x] Keep the local pre-push hook and installer as the only enforcement mechanism.
- [x] Verify `--check`, `bash -n`, and local hook pass/fail behavior.
- [x] Push the corrected `devv` and `main` branches.

## Context / Notes
- Target files: `AGENTS.md`, `CONTRIBUTING.md`, `README.md`, `scripts/sh/list_sources.sh`, `docs/listing/listing.txt`
- Constraint: All verification runs locally. No remote automation is used.
