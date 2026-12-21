# Project Verification Evidence

This directory contains sealed, project-local verification evidence for Hexanna IIVX delivery gates.

## Layout

- `tasks/task-035-final-delivery/audit-001/`: scoped task verification package (revision 3) with `VERIFICATION.md`, `VERIFICATION.pdf`, `manifest.json`, and screenshot history in `screenshots/run-001/`, `screenshots/run-002/`, and `screenshots/run-003/`.
- `global/`: global verified report (`GLOBAL_VERIFICATION.md`, `GLOBAL_VERIFICATION.pdf`, `manifest.json`) and copied verified screenshots.
- `index.json`: machine-readable package index.

## Audit Contract

Every evidence image is rendered from actual project artifacts (compiled PDF pages, captured container test output, CLI transcripts, and committed benchmark JSON summaries). Each manifest records the scope, goals, screenshot SHA-256 hashes, Markdown and PDF hashes, revision, score, and seal.

Run the portable auditor from the repository root:

```bash
node <skill-dir>/scripts/audit-verification-packages.mjs .
```

Exit code 0 confirms that every package is sealed, linked, scored 100/100, and consistent with the global report.
