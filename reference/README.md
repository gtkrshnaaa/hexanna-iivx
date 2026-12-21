# Reference Corpus: Q1, Q2, and Q3 Software Engineering Venues

Open-access full-text papers collected for the three-tier manuscript portfolio. Each PDF is grouped by the Scopus quartile of its venue and recorded in `manifest.json` with title, authors, venue, year, DOI, license, source URL, file size, and SHA-256 digest.

## At a Glance

| Tier | Papers | Venues | Size |
|------|--------|--------|------|
| Q1 | 40 | Journal of Systems and Software, Information and Software Technology, Empirical Software Engineering | 131.8 MB |
| Q2 | 46 | Automated Software Engineering, Journal of Software: Evolution and Process, Software Quality Journal, IET Software (Q2 fallback for Tier 3) | 99.2 MB |
| Q3 | 16 | International Journal of Software Engineering and Knowledge Engineering | 29.2 MB |
| Total | 102 | 8 journals | 260.2 MB |

The full per-paper index is in [INDEX.md](INDEX.md). Machine-readable metadata is in [manifest.json](manifest.json).

## Directory Layout

```text
reference/
  README.md          # This document
  INDEX.md           # Per-paper index with links
  manifest.json      # Canonical metadata and integrity digests
  q1/                # Q1 venue PDFs
  q2/                # Q2 venue PDFs
  q3/                # Q3 venue PDFs
```

## Selection Protocol

- Quartile anchors were verified against Scopus and Scimago Journal Rank 2025 data in December 2026.
- Papers are grouped by the actual quartile of the publishing venue. IET Software is Q2, so its papers live under `q2/` even though it is a higher-quartile fallback target for the Tier 3 manuscript.
- Only lawfully accessible open-access versions were downloaded. Paywalled or Cloudflare-gated publisher PDFs were not bypassed.
- Sources include publisher PDFs, arXiv author versions, institutional repositories, and open preprint records. The `source_kind` field in the manifest distinguishes `publisher-pdf`, `arxiv`, `repository`, and `preprint`.
- Every file was validated by PDF magic bytes, size, and SHA-256 digest. Files larger than 25 MB were rejected.
- Candidate discovery used OpenAlex, Crossref, DOAJ, and Unpaywall. The corpus is intentionally broad: it covers LLM agents, code generation, software testing, fault localization, data engineering, query processing, reproducibility, and empirical software engineering methods.

## Quartile Anchors

| Tier | Venue | ISSN | Scopus/SJR 2025 position |
|------|-------|------|--------------------------|
| Q1 | Journal of Systems and Software | 0164-1212 | Q1 in all three subject categories |
| Q1 | Information and Software Technology | 0950-5849 | Q1 |
| Q1 | Empirical Software Engineering | 1382-3256 | Q1 |
| Q2 | Automated Software Engineering | 0928-8910 | Q2 in Software |
| Q2 | Journal of Software: Evolution and Process | 2047-7481 | Q2 |
| Q2 | Software Quality Journal | 0963-9314 | Q2 |
| Q2 | IET Software | 1751-8806 | Q2, used as the higher-quartile fallback for the Tier 3 manuscript |
| Q3 | International Journal of Software Engineering and Knowledge Engineering | 0218-1940 | Q3 in all four subject categories |

Quartiles are recalculated annually. Re-verify each venue on the Scopus Source List before submitting a manuscript.

## Licensing and Redistribution

The manifest records the license reported by the open-access source when available. Publisher and repository terms still apply to each PDF. Do not remove copyright notices or license statements. If a license is unknown, treat the file as reference-only and verify reuse terms before quoting figures or text.

## Verification

```bash
./scripts/sh/verify_reference_corpus.sh
```

The verifier checks manifest completeness, tier paths, PDF magic bytes, file sizes, SHA-256 digests, duplicate identifiers, and unmanifested PDFs. It exits non-zero on any mismatch.

## Caveats

- Six Q2 records are open preprints hosted by Research Square. They are marked `source_kind: preprint` and should be replaced with the published version if the final article becomes openly accessible.
- The Q3 corpus is smaller because IJSEKE exposes fewer open-access full texts. The included set favors papers that can be read and cited lawfully over paywalled PDFs.
- IET Software is a Q2 venue. Its papers are grouped under `q2/` to keep quartile labels accurate, even though the Tier 3 manuscript may target it as a higher-quartile fallback.
- Titles and metadata come from the discovery APIs. Verify bibliographic details against the publisher record before citing.
