---
id: "025"
title: "Add deterministic source code listing script"
type: "feature"
status: "in-progress"
created_at: "2026-12-12"
updated_at: "2026-12-12"
---

# [Feature] Add deterministic source code listing script

## Description
Add a deterministic shell bundle that emits every source, test, benchmark, configuration, and key documentation file into `docs/listing/listing.txt`, with each entry showing the relative path followed by its contents. Task files, generated data, secrets, binaries, and the listing itself are excluded.

## Acceptance Criteria
- [ ] Add `scripts/sh/list_sources.sh` with explicit inclusion and exclusion rules.
- [ ] Generate `docs/listing/listing.txt` containing path headers followed by verbatim file contents.
- [ ] Verify the listing excludes `tasks/`, `task-helper.sh`, generated data, secrets, binaries, and `docs/listing/`.
- [ ] Verify two consecutive runs produce identical output.
- [ ] Keep the script passing `bash -n`.

## Context / Notes
- Target files: `scripts/sh/list_sources.sh`, `docs/listing/listing.txt`
- Dependencies: Bash, POSIX text utilities, no Python runtime required
