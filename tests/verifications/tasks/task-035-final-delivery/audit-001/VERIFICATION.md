# TASK VERIFICATION - Three-tier delivery and sealed evidence (Revision 3)

- Status: **VERIFIED**
- Package score: **100/100**
- Revision: 3
- Generated: 2026-12-21T16:41:09.000Z
- Project: hexanna-iivx
- Target: local repository and compiled tier PDFs
- Run: task-035-run-003
- Git commit: `9801ff5`
- Audit scope: task `task-035`
- Environment: Linux x86_64, Docker 29.9.2, Python 3.11.18, Node 22.22.1, Chrome 158
- Browser: Chrome headless at 1600x1040 to 1600x1160
- Vision model: opencode vision review
- Evidence spec SHA-256: `64fef6fc7334a2772d8425cf8cf43ff3579eabd4b5958812867b72d44a6759de`

## Executive Result

Every required state in the task-035 delivery scope reached 100/100 with goal and intent PASS in revision 3. All three tier manuscripts compile cleanly to current PDFs with verified DOI-backed bibliographies, tightened abstracts, keywords, declarations, positioning tables, and formal bounds; Tier 1 repeated-trial evidence and Tier 2 live OpenCode Go evidence remain reconciled with committed JSON; the CLI walkthrough and full containerized pytest suite (including live OpenCode Go smoke tests) pass; and the Tier 3 reproduction package verifies all 8 workload conditions under the 4 GB container cap.

## Audit Goals

| Goal | Priority | Requirement |
| :--- | :--- | :--- |
| three-tier-manuscripts | must | Three distinct tier manuscripts compile to current PDFs with strict anti-slop pass and resolved citations. |
| measured-evidence | must | Tier 1, Tier 2, and Tier 3 measured JSON evidence is consistent and drives figures and tables. |
| cli-runtime-tests | must | CLI commands and the containerized test suite execute successfully. |
| reproduction-package | must | The Tier 3 reproduction package verifies outputs under the 4 GB cap and repository gates pass. |

## Coverage

| Metric | Value |
| :--- | :--- |
| Pages | 8 |
| Required states | 8 |
| Screenshots | 8 |
| Blocked states | 0 |
| Findings | 0 |
| Minimum score | 100/100 |

## Work Performed

| # | Page | Feature | Interaction | Expected | Goal | Intent | Score | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | /papers | overview | Rendered page 1 of each compiled PDF into a three-column contact sheet. | All three compiled PDF covers are visible with titles, page counts, sizes, and hashes. | PASS | PASS | 100/100 | [papers/overview](screenshots/run-003/papers/overview/three-manuscript-covers.png) |
| 2 | /papers/tier1-jss | results | Rendered page 10 of the current Tier 1 PDF beside repeated-trial anchors read from benchmark JSON. | Compiled Tier 1 results page shows the repeated-trial peak RSS figure with uncertainty and matching anchors. | PASS | PASS | 100/100 | [papers/tier1-jss/results](screenshots/run-003/papers/tier1-jss/results/measured-results.png) |
| 3 | /papers/tier2-ase | results | Rendered page 12 of the current Tier 2 PDF beside live model recovery and cost metrics from the measured JSON. | Compiled Tier 2 results page shows live OpenCode Go model tables, cost anchors, and live recovery text. | PASS | PASS | 100/100 | [papers/tier2-ase/results](screenshots/run-003/papers/tier2-ase/results/recovery-results.png) |
| 4 | /papers/tier3-ijseke | results | Rendered page 9 of the current Tier 3 PDF beside portability metrics from the measured JSON. | Compiled Tier 3 results page shows measured metadata payload table and figure with matching anchors. | PASS | PASS | 100/100 | [papers/tier3-ijseke/results](screenshots/run-003/papers/tier3-ijseke/results/portability-results.png) |
| 5 | /tests | suite | Captured actual stdout from the containerized pytest command with live OpenCode Go credentials supplied at runtime and rendered it as a terminal transcript. | Test transcript shows collected 99 items, 98 passed, 1 skipped, exit code 0, with live OpenCode Go tests executed. | PASS | PASS | 100/100 | [tests/suite](screenshots/run-003/tests/suite/full-container-pytest.png) |
| 6 | /benchmarks | evidence | Computed every displayed value from committed benchmark JSON at render time for revision 3. | Three cards show consistent repeated-trial, live-model, and portability values with no clipping. | PASS | PASS | 100/100 | [benchmarks/evidence](screenshots/run-003/benchmarks/evidence/measured-evidence-board.png) |
| 7 | /cli | commands | Ran real hexanna commands in a fresh 4096 MB capped network-isolated container against a deterministic mixed-format dataset. | Transcript shows doctor, inspect, profile, missing-path error, wrong-column error, corrected query, and replay success. | PASS | PASS | 100/100 | [cli/commands](screenshots/run-003/cli/commands/doctor-inspect-query-walkthrough.png) |
| 8 | /reproduction | package | Captured actual gate commands and outputs against the current commit. | Listing check passes, shell syntax is valid, verify_package reports verified true for 4 workloads and 8 conditions, and PDF metadata is listed. | PASS | PASS | 100/100 | [reproduction/package](screenshots/run-003/reproduction/package/verification-gates.png) |

## Coverage Ledger

| State | Page | Feature | Required | Status | Score | Goal | Intent | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| papers/overview | /papers | overview | yes | passed | 100/100 | PASS | PASS | [papers/overview](screenshots/run-003/papers/overview/three-manuscript-covers.png) |
| papers/tier1-jss/results | /papers/tier1-jss | results | yes | passed | 100/100 | PASS | PASS | [papers/tier1-jss/results](screenshots/run-003/papers/tier1-jss/results/measured-results.png) |
| papers/tier2-ase/results | /papers/tier2-ase | results | yes | passed | 100/100 | PASS | PASS | [papers/tier2-ase/results](screenshots/run-003/papers/tier2-ase/results/recovery-results.png) |
| papers/tier3-ijseke/results | /papers/tier3-ijseke | results | yes | passed | 100/100 | PASS | PASS | [papers/tier3-ijseke/results](screenshots/run-003/papers/tier3-ijseke/results/portability-results.png) |
| tests/suite | /tests | suite | yes | passed | 100/100 | PASS | PASS | [tests/suite](screenshots/run-003/tests/suite/full-container-pytest.png) |
| benchmarks/evidence | /benchmarks | evidence | yes | passed | 100/100 | PASS | PASS | [benchmarks/evidence](screenshots/run-003/benchmarks/evidence/measured-evidence-board.png) |
| cli/commands | /cli | commands | yes | passed | 100/100 | PASS | PASS | [cli/commands](screenshots/run-003/cli/commands/doctor-inspect-query-walkthrough.png) |
| reproduction/package | /reproduction | package | yes | passed | 100/100 | PASS | PASS | [reproduction/package](screenshots/run-003/reproduction/package/verification-gates.png) |

## Screenshot Evidence

### papers/overview

![Three compiled tier manuscript covers](screenshots/run-003/papers/overview/three-manuscript-covers.png)

- Page: `/papers` (local://paper-portfolio)
- Feature: overview (page)
- Interaction: Rendered page 1 of each compiled PDF into a three-column contact sheet.
- Expected: All three compiled PDF covers are visible with titles, page counts, sizes, and hashes.
- Description: The screenshot shows the three current compiled PDF cover pages in a three-column grid with venue labels, titles, page counts, byte sizes, and SHA-256 prefixes. All three covers fit inside their cards without clipping or overlap.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/papers/overview/three-manuscript-covers.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: Tier 1 cover shows 17 pages and sha256 prefix 0b9a08cece2e5907. Tier 2 cover shows 16 pages and sha256 prefix d6a66ba2822a3857. Tier 3 cover shows 13 pages and sha256 prefix c1a34511358142d4.

### papers/tier1-jss/results

![Tier 1 results page](screenshots/run-003/papers/tier1-jss/results/measured-results.png)

- Page: `/papers/tier1-jss` (local://paper/tier1-jss/main.pdf#page=10)
- Feature: results (state)
- Interaction: Rendered page 10 of the current Tier 1 PDF beside repeated-trial anchors read from benchmark JSON.
- Expected: Compiled Tier 1 results page shows the repeated-trial peak RSS figure with uncertainty and matching anchors.
- Description: The screenshot shows page 10 of 17 from paper/tier1-jss/main.pdf with Figure 2 peak RSS error-bar plot and repeated-trial results text. The left panel shows 108 runs, 81 success, 27 OOM_KILLED, mean RSS 190.0/415.0/840.3 MB, overhead +34.3%/+0.4%/-1.9%, and prompt token range 2,269 to 2,448. No clipping or text overflow is visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/papers/tier1-jss/results/measured-results.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: Page image is a direct render from main.pdf. Measured anchors match comprehensive_benchmarks.json with 3 repetitions per cell.

### papers/tier2-ase/results

![Tier 2 live OpenCode Go results page](screenshots/run-003/papers/tier2-ase/results/recovery-results.png)

- Page: `/papers/tier2-ase` (local://paper/tier2-ase/main.pdf#page=12)
- Feature: results (state)
- Interaction: Rendered page 12 of the current Tier 2 PDF beside live model recovery and cost metrics from the measured JSON.
- Expected: Compiled Tier 2 results page shows live OpenCode Go model tables, cost anchors, and live recovery text.
- Description: The screenshot shows page 12 of 16 from paper/tier2-ase/main.pdf with the live OpenCode Go results paragraph, Table 6 overall model recovery, Table 7 token and cost measurements, and Table 8 per-class live taxonomy. The anchors list 48 live episodes (24 per model), DeepSeek and Claude Haiku recovery 24/24 with 100% semantic verification, mean retries 4.417/2.875, and replay baselines Conservative 21/24 and Optimistic 24/24. The page and panels are fully visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/papers/tier2-ase/results/recovery-results.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: Live model tables match reliability_live_benchmarks.json. Replay baselines match reliability_benchmarks.json. No clipping or unreadable overlap.

### papers/tier3-ijseke/results

![Tier 3 portability results page](screenshots/run-003/papers/tier3-ijseke/results/portability-results.png)

- Page: `/papers/tier3-ijseke` (local://paper/tier3-ijseke/main.pdf#page=9)
- Feature: results (state)
- Interaction: Rendered page 9 of the current Tier 3 PDF beside portability metrics from the measured JSON.
- Expected: Compiled Tier 3 results page shows measured metadata payload table and figure with matching anchors.
- Description: The screenshot shows page 9 of 13 from paper/tier3-ijseke/main.pdf with Table 4 measured metadata-first protocol footprint, Figure 2 metadata payload footprint, and the start of the replication-steps discussion. The anchors show 4096 MB cgroup limit, 8/8 verified conditions, peak RSS range 149.28 to 209.16 MB, and token ranges schema 76-100 and profile 26-28. The full page fits within the frame.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/papers/tier3-ijseke/results/portability-results.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: Metadata figure and failure probe table match portability_benchmarks.json. All 8 workload conditions (4 workloads x 2 memory limits) are verified. No clipping or overflow.

### tests/suite

![Full containerized pytest suite](screenshots/run-003/tests/suite/full-container-pytest.png)

- Page: `/tests` (local://tests/pytest)
- Feature: suite (state)
- Interaction: Captured actual stdout from the containerized pytest command with live OpenCode Go credentials supplied at runtime and rendered it as a terminal transcript.
- Expected: Test transcript shows collected 99 items, 98 passed, 1 skipped, exit code 0, with live OpenCode Go tests executed.
- Description: The screenshot shows the full pytest summary with all test files listed, collected 99 items, 98 passed, 1 skipped, and an EXIT 0 - PASS badge. Live OpenCode Go integration tests for Anthropic and OpenAI-compatible gateways passed; the single skipped test requires Gemini credentials. All test rows are visible without clipping.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/tests/suite/full-container-pytest.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: All test file rows are visible without clipping. No failures or errors reported. Live OpenCode Go chat and tool-calling smoke tests executed and passed.

### benchmarks/evidence

![Measured evidence board](screenshots/run-003/benchmarks/evidence/measured-evidence-board.png)

- Page: `/benchmarks` (local://benchmarks/evidence)
- Feature: evidence (state)
- Interaction: Computed every displayed value from committed benchmark JSON at render time for revision 3.
- Expected: Three cards show consistent repeated-trial, live-model, and portability values with no clipping.
- Description: The screenshot shows three evidence cards: Tier 1 with 108 repeated-trial runs (36 cells x 3 repetitions), 81 success, 27 OOM_KILLED, mean RSS, overhead, and token ranges; Tier 2 with 48 replay and 48 live OpenCode Go episodes, recovery counts, retries, breaker bounds, and control runs; Tier 3 with the 4096 MB cgroup cap, 8/8 verified conditions, RSS range, metadata token range, and expected digest prefix. Cross-artifact integrity notes and commit footer are visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/benchmarks/evidence/measured-evidence-board.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: All values match four source JSON files. No card text overflows its boundary.

### cli/commands

![CLI command and failure recovery walkthrough](screenshots/run-003/cli/commands/doctor-inspect-query-walkthrough.png)

- Page: `/cli` (local://cli/walkthrough)
- Feature: commands (state)
- Interaction: Ran real hexanna commands in a fresh 4096 MB capped network-isolated container against a deterministic mixed-format dataset.
- Expected: Transcript shows doctor, inspect, profile, missing-path error, wrong-column error, corrected query, and replay success.
- Description: The screenshot shows the terminal transcript: doctor returns status ok with 256 MB memory ceiling; inspect reports 120000 rows and 5 columns; profile returns four distinct statuses; missing path exits 1 with a clean error; wrong-column query exits 1 with a Binder Error; corrected query writes 4 rows; replay reports success with 3 iterations, 0 tool errors, and empty error_classes.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/cli/commands/doctor-inspect-query-walkthrough.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: All commands and outputs are visible in one frame. No tracebacks or hidden clipping.

### reproduction/package

![Reproduction verifier and repository gates](screenshots/run-003/reproduction/package/verification-gates.png)

- Page: `/reproduction` (local://reproduction/gates)
- Feature: package (state)
- Interaction: Captured actual gate commands and outputs against the current commit.
- Expected: Listing check passes, shell syntax is valid, verify_package reports verified true for 4 workloads and 8 conditions, and PDF metadata is listed.
- Description: The screenshot shows the listing check reporting 161 files current, shell syntax valid, verify_package JSON with verified true, zero failures, four workloads, eight measurements across 256MB and 64MB limits, expected digest 6c1c9cd864edd0c2..., and container memory limit 4096.0 MB, followed by pdfinfo title, page count, file size, and SHA-256 prefix for all three manuscripts (17, 16, and 13 pages).
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-003/reproduction/package/verification-gates.png`
- Revision captured: 3
- Issues: none
- Recommendations: none
- Observations: All gate outputs are complete and legible. No absolute host path is present in the listing check line.


## Findings and Fixes

Revision 3 closed the Scopus submission-readiness findings raised during the editorial audit. Unverifiable bibliography entries were replaced with publications verified against Crossref or arXiv metadata and DOIs were added to every article and conference entry. Tier 2 and Tier 3 abstracts were reduced below the 250-word limit. Keywords, declarations, data availability, and code availability statements were added to all three manuscripts. Tier 2 and Tier 3 received structural positioning tables and formal equations for the iteration bound, recovery rate, and token estimate. Structure tests now enforce abstract length, keywords, declarations, and DOI coverage. Every required state passed visual review at 100/100 after inspecting all eight captured images; earlier revisions remain preserved under their run directories.

## Blocked and Untested Items

- One live Gemini integration test is skipped because Gemini credentials are not configured. Both OpenCode Go live models (DeepSeek V4.1 Flash and Claude Haiku 5.5) were exercised by the containerized integration tests and passed.
- No required screenshot state is blocked or missing.

## Console Errors and Network Failures

- Console errors: 0
- Failed network requests: 0
- Blocked popups: 0
- The evidence pages were rendered locally from repository artifacts; the only network use was the credentialed live OpenCode Go smoke tests inside the pytest container.

## Existing Evidence Audit

Revisions 1 and 2 of this package were audited before revision 3 and all eight states passed at 100/100; their screenshots remain at `screenshots/run-001/` and `screenshots/run-002/`. Revision 3 re-ran the complete containerized test suite with live model credentials, the CLI walkthrough, repository gates, and regenerated all eight screenshots from the current commit after bibliography remediation and manuscript structural improvements. No stale, missing, or sub-100 evidence was carried forward.

## Revision History

| Revision | Status | Score | Run | Screenshots | Generated |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | verified | 100/100 | task-035-run-001 | 8 | 2026-12-21T11:55:28.000Z |
| 2 | verified | 100/100 | task-035-run-002 | 8 | 2026-12-21T15:54:38.000Z |
| 3 | verified | 100/100 | task-035-run-003 | 8 | 2026-12-21T16:41:09.000Z |

## Verification Seal

- Manifest: `manifest.json`
- PDF: `VERIFICATION.pdf`
- Seal: `9d6d397191e0ec71ae62f7c173eb44a2c82376757ccfc8cc0e904a0df04ef23f`
- Screenshot hashes: 8 files hashed in the manifest.

## Artifacts and Reproduce Commands

```bash
./scripts/sh/build_manuscripts.sh
./scripts/sh/list_sources.sh --check
python3 benchmarks/portability/verify_package.py
HEXANNA_LIVE_ENV_FILE=/tmp/opencode/opencode-go.env ./scripts/sh/run_live_reliability.sh
docker run --rm --memory=2048m --cpus=2 --env-file /tmp/opencode/opencode-go.env \
  -v "$PWD":/app -w /app -e PYTHONPATH=/app/src:/app \
  hexanna-dev:local pytest tests/ -q -p no:cacheprovider
node <skill-dir>/scripts/render-verification-pdf.mjs \
  tests/verifications/tasks/task-035-final-delivery/audit-001/VERIFICATION.md
node <skill-dir>/scripts/audit-verification-packages.mjs .
```
