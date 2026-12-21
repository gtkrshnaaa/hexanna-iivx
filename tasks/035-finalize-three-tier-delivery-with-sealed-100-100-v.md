---
id: "035"
title: "Finalize three-tier delivery with sealed 100/100 verification evidence"
type: "docs"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Docs] Finalize three-tier delivery with sealed 100/100 verification evidence

## Description
Compile all three manuscripts to current PDFs with the containerized LaTeX toolchain, run anti-slop checks and full tests, publish a project-local sealed verification evidence package under `tests/verifications` with a 100/100 minimum score, update final documentation and listing, push `devv` and merge to `main`, and clean up local Docker containers and images.

## Acceptance Criteria
- [ ] Tier 1, Tier 2, and Tier 3 manuscripts compile cleanly to current PDFs via containerized Tectonic
- [ ] Strict anti-slop analysis passes on all three manuscripts and citation keys resolve
- [ ] Full containerized test suite passes and source listing check passes
- [ ] `tests/verifications` package exists with VERIFICATION.md, VERIFICATION.pdf, manifest.json, hashed screenshots, seal, global report, and index.json
- [ ] Portable verification auditor exits 0 with score 100/100 and zero issues
- [ ] All evidence images are visually inspected and scored 100/100 with goal and intent PASS
- [ ] Final README/paper docs reflect all three completed tiers and measured evidence
- [ ] Commits pushed to `devv`, fast-forward merged to `main`, listing check passed on both
- [ ] Docker containers and project images cleaned up with reclaimed space reported

## Context / Notes
- Evidence root: `tests/verifications/`.
- Global verification path: `tests/verifications/global/GLOBAL_VERIFICATION.md` and `.pdf`.
- Compile command: `tectonic -X compile main.tex --keep-logs` inside `hexanna-latex:local` with mounted tier directory.
- Host cleanup target: remove `hexanna-latex:local` and `hexanna-dev:local` images after final verification, prune dangling objects.
