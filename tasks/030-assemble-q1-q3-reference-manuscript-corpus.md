---
id: "030"
title: "Assemble Q1-Q3 reference manuscript corpus"
type: "research"
status: "in-progress"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Research] Assemble Q1-Q3 Reference Manuscript Corpus

## Description
Collect lawfully accessible open-access full-text papers from the Q1, Q2, and Q3 venues that anchor the three-tier manuscript portfolio. Group the PDFs under `reference/q1/`, `reference/q2/`, and `reference/q3/`, record complete bibliographic and integrity metadata in `reference/manifest.json`, and publish a human-readable index plus a verifier that checks every file.

## Acceptance Criteria
- [x] Discover candidates from the anchor venues through OpenAlex, Crossref, DOAJ, and Unpaywall
- [x] Download only open-access PDFs and validate magic bytes, size, and SHA-256 digest
- [x] Group the corpus under `reference/q1/`, `reference/q2/`, and `reference/q3/` by actual venue quartile
- [x] Write `reference/manifest.json`, `reference/README.md`, and `reference/INDEX.md`
- [x] Add `scripts/sh/verify_reference_corpus.sh` and a unit test that verifies the manifest against disk
- [x] Run the full test suite green in an isolated container

## Context / Notes
- Q1 anchors: Journal of Systems and Software, Information and Software Technology, Empirical Software Engineering.
- Q2 anchors: Automated Software Engineering, Journal of Software: Evolution and Process, Software Quality Journal, plus IET Software as a Q2 fallback for the Tier 3 manuscript.
- Q3 anchor: International Journal of Software Engineering and Knowledge Engineering.
- Corpus result: 102 PDFs, 260.2 MB, split into 40 Q1, 46 Q2, and 16 Q3 papers.
- IET Software is Q2, so its papers are stored under `reference/q2/` to keep quartile labels accurate.
- Six Q2 records are Research Square preprints and are marked `source_kind: preprint`.
- Paywalled and Cloudflare-gated publisher PDFs were not bypassed.
