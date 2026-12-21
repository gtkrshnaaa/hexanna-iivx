---
id: "041"
title: "Audit manuscripts for Scopus submission and remediate citation and structural gaps"
type: "docs"
status: "done"
created_at: "2026-12-21"
updated_at: "2026-12-21"
---

# [Docs] Audit manuscripts for Scopus submission and remediate citation and structural gaps

## Description
Audit all three tier manuscripts against Scopus journal submission expectations, verify every bibliography record against live bibliographic registries, replace unverifiable references with real DOI-backed literature, tighten abstracts, add keywords and declarations, add related-work positioning tables and formal bounds, rebuild PDFs, update verification evidence, and publish the corrected manuscripts.

## Acceptance Criteria
- [x] Every reference in all three bibliography files maps to a verified real publication or official software/specification record with DOI or URL
- [x] All in-text citation keys resolve after bibliography remediation
- [x] Tier 2 and Tier 3 abstracts are within 150 to 250 words
- [x] All three manuscripts include keywords, declarations, data availability, and code availability statements
- [x] Tier 2 and Tier 3 related work include positioning comparison tables; Tier 2 and Tier 3 include formal protocol or bound equations
- [x] Manuscript structure tests enforce abstract limits, bibliography DOI coverage, and declarations presence
- [x] All three PDFs compile cleanly with containerized Tectonic and zero layout warnings
- [x] Containerized test suite passes and source listing check passes
- [x] Verification evidence revision 3 is sealed at 100/100 with auditor issues empty
- [x] Changes are committed and pushed to devv and fast-forward merged to main
- [x] Local Docker resources are cleaned up after verification

## Context / Notes
- Prior audit found unverifiable bibliography entries, abstracts over 250 words in Tier 2 and Tier 3, missing keywords and declarations, and missing related-work positioning tables in Tier 2 and Tier 3.
- Live bibliographic verification uses Crossref and arXiv metadata.
