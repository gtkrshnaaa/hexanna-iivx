# TASK VERIFICATION - Three-tier delivery and sealed evidence

- Status: **VERIFIED**
- Package score: **100/100**
- Revision: 1
- Generated: 2026-12-21T11:55:28.000Z
- Project: hexanna-iivx
- Target: local repository and compiled tier PDFs
- Run: task-035-run-001
- Git commit: `ef00fee`
- Audit scope: task `task-035`
- Environment: Linux x86_64, Docker 29.9.2, Python 3.11.18, Node 22.22.1, Chrome 158
- Browser: Chrome headless at 1600x1040 to 1600x1180
- Vision model: opencode vision review
- Evidence spec SHA-256: `668eb17839c5cfe9f435658f8c1fc7252fc90c2ab2bb58c51cd8bd4f61027676`

## Executive Result

Every required state in the task-035 delivery scope reached 100/100 with goal and intent PASS. All three tier manuscripts compile to current PDFs, measured JSON artifacts are consistent, the CLI walkthrough and full containerized pytest suite pass, and the Tier 3 reproduction package verifies all four outputs under the 4 GB container cap.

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
| 1 | /papers | overview | Rendered page 1 of each compiled PDF into a three-column contact sheet. | All three compiled PDF covers are visible with titles, page counts, sizes, and hashes. | PASS | PASS | 100/100 | [papers/overview](screenshots/run-001/papers/overview/three-manuscript-covers.png) |
| 2 | /papers/tier1-jss | results | Rendered page 10 of the current Tier 1 PDF beside measured anchors read from benchmark JSON. | Compiled Tier 1 results page shows the measured peak RSS figure and results text with matching anchors. | PASS | PASS | 100/100 | [papers/tier1-jss/results](screenshots/run-001/papers/tier1-jss/results/measured-results.png) |
| 3 | /papers/tier2-ase | results | Rendered page 8 of the current Tier 2 PDF beside reliability metrics from the measured JSON. | Compiled Tier 2 results page shows recovery figures and measured reliability anchors. | PASS | PASS | 100/100 | [papers/tier2-ase/results](screenshots/run-001/papers/tier2-ase/results/recovery-results.png) |
| 4 | /papers/tier3-ijseke | results | Rendered page 8 of the current Tier 3 PDF beside portability metrics from the measured JSON. | Compiled Tier 3 results page shows metadata footprint table and figure with measured anchors. | PASS | PASS | 100/100 | [papers/tier3-ijseke/results](screenshots/run-001/papers/tier3-ijseke/results/portability-results.png) |
| 5 | /tests | suite | Captured actual stdout from the containerized pytest command and rendered it as a terminal transcript. | Test transcript shows collected 83 items, 79 passed, 4 skipped, exit code 0. | PASS | PASS | 100/100 | [tests/suite](screenshots/run-001/tests/suite/full-container-pytest.png) |
| 6 | /benchmarks | evidence | Computed every displayed value from committed benchmark JSON at render time. | Three cards show consistent measured Tier 1, Tier 2, and Tier 3 values with no clipping. | PASS | PASS | 100/100 | [benchmarks/evidence](screenshots/run-001/benchmarks/evidence/measured-evidence-board.png) |
| 7 | /cli | commands | Ran real hexanna commands in a fresh 4096 MB capped container against a deterministic mixed-format dataset. | Transcript shows doctor, inspect, profile, missing-path error, wrong-column error, corrected query, and replay success. | PASS | PASS | 100/100 | [cli/commands](screenshots/run-001/cli/commands/doctor-inspect-query-walkthrough.png) |
| 8 | /reproduction | package | Captured actual gate commands and outputs against the current commit. | Listing check passes, shell syntax is valid, verify_package reports verified true for 4 workloads, and PDF metadata is listed. | PASS | PASS | 100/100 | [reproduction/package](screenshots/run-001/reproduction/package/verification-gates.png) |

## Coverage Ledger

| State | Page | Feature | Required | Status | Score | Goal | Intent | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| papers/overview | /papers | overview | yes | passed | 100/100 | PASS | PASS | [papers/overview](screenshots/run-001/papers/overview/three-manuscript-covers.png) |
| papers/tier1-jss/results | /papers/tier1-jss | results | yes | passed | 100/100 | PASS | PASS | [papers/tier1-jss/results](screenshots/run-001/papers/tier1-jss/results/measured-results.png) |
| papers/tier2-ase/results | /papers/tier2-ase | results | yes | passed | 100/100 | PASS | PASS | [papers/tier2-ase/results](screenshots/run-001/papers/tier2-ase/results/recovery-results.png) |
| papers/tier3-ijseke/results | /papers/tier3-ijseke | results | yes | passed | 100/100 | PASS | PASS | [papers/tier3-ijseke/results](screenshots/run-001/papers/tier3-ijseke/results/portability-results.png) |
| tests/suite | /tests | suite | yes | passed | 100/100 | PASS | PASS | [tests/suite](screenshots/run-001/tests/suite/full-container-pytest.png) |
| benchmarks/evidence | /benchmarks | evidence | yes | passed | 100/100 | PASS | PASS | [benchmarks/evidence](screenshots/run-001/benchmarks/evidence/measured-evidence-board.png) |
| cli/commands | /cli | commands | yes | passed | 100/100 | PASS | PASS | [cli/commands](screenshots/run-001/cli/commands/doctor-inspect-query-walkthrough.png) |
| reproduction/package | /reproduction | package | yes | passed | 100/100 | PASS | PASS | [reproduction/package](screenshots/run-001/reproduction/package/verification-gates.png) |

## Screenshot Evidence

### papers/overview

![Three compiled tier manuscript covers](screenshots/run-001/papers/overview/three-manuscript-covers.png)

- Page: `/papers` (local://paper-portfolio)
- Feature: overview (page)
- Interaction: Rendered page 1 of each compiled PDF into a three-column contact sheet.
- Expected: All three compiled PDF covers are visible with titles, page counts, sizes, and hashes.
- Description: The screenshot shows the three current compiled PDF cover pages in a three-column grid with venue labels, titles, page counts, byte sizes, and SHA-256 prefixes. All three covers fit inside their cards without clipping or overlap.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/papers/overview/three-manuscript-covers.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: Tier 1 cover shows 16 pages and sha256 prefix 771ebae2d605bcc4. Tier 2 cover shows 12 pages and sha256 prefix b23d8f2ac60676cf. Tier 3 cover shows 11 pages and sha256 prefix ec852e1614f1581d.

### papers/tier1-jss/results

![Tier 1 results page](screenshots/run-001/papers/tier1-jss/results/measured-results.png)

- Page: `/papers/tier1-jss` (local://paper/tier1-jss/main.pdf#page=10)
- Feature: results (state)
- Interaction: Rendered page 10 of the current Tier 1 PDF beside measured anchors read from benchmark JSON.
- Expected: Compiled Tier 1 results page shows the measured peak RSS figure and results text with matching anchors.
- Description: The screenshot shows page 10 of 16 from paper/tier1-jss/main.pdf with Figure 2 peak RSS plot and measured results text. The left panel shows 36 cells, 27 success, 9 OOM_KILLED, RSS values 189.4/413.3/840.9 MB, overhead +35.8%/+11.1%/+1.7%, and token range 2278 to 2458. No clipping or text overflow is visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/papers/tier1-jss/results/measured-results.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: Page image is a direct render from main.pdf. Measured anchors match comprehensive_benchmarks.json.

### papers/tier2-ase/results

![Tier 2 recovery results page](screenshots/run-001/papers/tier2-ase/results/recovery-results.png)

- Page: `/papers/tier2-ase` (local://paper/tier2-ase/main.pdf#page=8)
- Feature: results (state)
- Interaction: Rendered page 8 of the current Tier 2 PDF beside reliability metrics from the measured JSON.
- Expected: Compiled Tier 2 results page shows recovery figures and measured reliability anchors.
- Description: The screenshot shows page 8 of 12 from paper/tier2-ase/main.pdf with Figure 1 recovery rate by fault class and Figure 2 episode outcomes. The anchors list 48 episodes, 21/24 MoE replay recovery, 24/24 flash replay recovery, and circuit-breaker bounds 4 cyclic, 4 consecutive errors, and 15 API calls. The page and panels are fully visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/papers/tier2-ase/results/recovery-results.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: Recovery figures match reliability_benchmarks.json. No clipping or unreadable overlap.

### papers/tier3-ijseke/results

![Tier 3 portability results page](screenshots/run-001/papers/tier3-ijseke/results/portability-results.png)

- Page: `/papers/tier3-ijseke` (local://paper/tier3-ijseke/main.pdf#page=8)
- Feature: results (state)
- Interaction: Rendered page 8 of the current Tier 3 PDF beside portability metrics from the measured JSON.
- Expected: Compiled Tier 3 results page shows metadata footprint table and figure with measured anchors.
- Description: The screenshot shows page 8 of 11 from paper/tier3-ijseke/main.pdf with Table 3 metadata footprint and Figure 2 metadata token footprint. The anchors show 4096 MB cgroup limit, 4/4 verified outputs, RSS range 147.32 to 164.81 MB, and token ranges schema 76-99 and profile 26-28. The full page fits within the frame.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/papers/tier3-ijseke/results/portability-results.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: Metadata table and figure match portability_benchmarks.json. No clipping or overflow.

### tests/suite

![Full containerized pytest suite](screenshots/run-001/tests/suite/full-container-pytest.png)

- Page: `/tests` (local://tests/pytest)
- Feature: suite (state)
- Interaction: Captured actual stdout from the containerized pytest command and rendered it as a terminal transcript.
- Expected: Test transcript shows collected 83 items, 79 passed, 4 skipped, exit code 0.
- Description: The screenshot shows the full pytest summary with all test files listed, collected 83 items, 79 passed, 4 skipped, and an EXIT 0 - PASS badge. The upper subtitle includes the final pass line; the footer identifies the four skipped live-API tests.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/tests/suite/full-container-pytest.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: All test file rows are visible without clipping. No failures or errors reported.

### benchmarks/evidence

![Measured evidence board](screenshots/run-001/benchmarks/evidence/measured-evidence-board.png)

- Page: `/benchmarks` (local://benchmarks/evidence)
- Feature: evidence (state)
- Interaction: Computed every displayed value from committed benchmark JSON at render time.
- Expected: Three cards show consistent measured Tier 1, Tier 2, and Tier 3 values with no clipping.
- Description: The screenshot shows three evidence cards: Tier 1 with 36 cells and measured RSS/overhead/token values, Tier 2 with 48 episodes and replay recovery plus breaker bounds and control runs, and Tier 3 with the 4096 MB cgroup cap, 4/4 verified workloads, RSS range, token range, and expected digest prefix. Cross-artifact integrity notes and commit footer are visible.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/benchmarks/evidence/measured-evidence-board.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: All values match source JSON files. No card text overflows its boundary.

### cli/commands

![CLI command and failure recovery walkthrough](screenshots/run-001/cli/commands/doctor-inspect-query-walkthrough.png)

- Page: `/cli` (local://cli/walkthrough)
- Feature: commands (state)
- Interaction: Ran real hexanna commands in a fresh 4096 MB capped container against a deterministic mixed-format dataset.
- Expected: Transcript shows doctor, inspect, profile, missing-path error, wrong-column error, corrected query, and replay success.
- Description: The screenshot shows the terminal transcript: doctor returns status ok with 256 MB memory ceiling; inspect reports 120000 rows and 5 columns; profile returns four distinct statuses; missing path exits 1 with a clean error; wrong-column query exits 1 with a Binder Error; corrected query writes 4 rows; replay reports success with 3 iterations, 0 tool errors, and empty error_classes.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/cli/commands/doctor-inspect-query-walkthrough.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: All commands and outputs are visible in one frame. No tracebacks or hidden clipping.

### reproduction/package

![Reproduction verifier and repository gates](screenshots/run-001/reproduction/package/verification-gates.png)

- Page: `/reproduction` (local://reproduction/gates)
- Feature: package (state)
- Interaction: Captured actual gate commands and outputs against the current commit.
- Expected: Listing check passes, shell syntax is valid, verify_package reports verified true for 4 workloads, and PDF metadata is listed.
- Description: The screenshot shows the listing check reporting 140 files current, shell syntax valid, verify_package JSON with verified true, zero failures, four workloads, expected digest 3f36eebd..., and container memory limit 4096.0 MB, followed by pdfinfo title, page count, file size, and SHA-256 prefix for all three manuscripts.
- Goal achieved: YES
- Matches intent: YES
- Score: 100/100
- Review verdict: pass
- Screenshot path: `screenshots/run-001/reproduction/package/verification-gates.png`
- Revision captured: 1
- Issues: none
- Recommendations: none
- Observations: All gate outputs are complete and legible. No absolute host path is present in the listing check line.


## Findings and Fixes

No findings were raised in revision 1. All eight required states passed first-pass visual review at 100/100. Before sealing, the listing check output was normalized to a repository-relative path and the affected evidence screenshots were recaptured; the manifest and hashes bind the final captured files.

## Blocked and Untested Items

- Four live API integration tests are skipped because credentialed endpoints are not supplied. Live model endpoints are marked `not_measured` in the corresponding manuscripts.
- No required screenshot state is blocked or missing.

## Console Errors and Network Failures

- Console errors: 0
- Failed network requests: 0
- Blocked popups: 0
- The evidence pages were rendered locally from repository artifacts with no external network requests.

## Existing Evidence Audit

No prior `tests/verifications` package existed at the start of this audit. This is revision 1 and no stale, missing, or sub-100 evidence was carried forward.

## Revision History

| Revision | Status | Score | Run | Screenshots | Generated |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | verified | 100/100 | task-035-run-001 | 8 | 2026-12-21T11:55:28.000Z |

## Verification Seal

- Manifest: `manifest.json`
- PDF: `VERIFICATION.pdf`
- Seal: `094aba25f0883ac59676058f0a897dbf9b1d895f3fb1061ebd7595880e5f981e`
- Screenshot hashes: 8 files hashed in the manifest.

## Artifacts and Reproduce Commands

```bash
./scripts/sh/build_manuscripts.sh
./scripts/sh/list_sources.sh --check
python3 benchmarks/portability/verify_package.py
docker run --rm --memory=4500m --cpus=4 -v "$PWD":/app -w /app -e PYTHONPATH=/app/src:/app \
  hexanna-dev:local python -m pytest tests/ -q -p no:cacheprovider
node <skill-dir>/scripts/render-verification-pdf.mjs \
  tests/verifications/tasks/task-035-final-delivery/audit-001/VERIFICATION.md
node <skill-dir>/scripts/audit-verification-packages.mjs .
```
