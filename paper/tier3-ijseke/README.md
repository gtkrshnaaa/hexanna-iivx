# Tier 3 Manuscript (Q3 Target): IJSEKE

## Working Title

Metadata-First Querying for Out-of-Core Data Engineering on Commodity Laptops: Design, Protocol, and Replication

## Venue

- Primary target: International Journal of Software Engineering and Knowledge Engineering (World Scientific), Scopus SJR 2025 Q3 in all four subject categories, SJR 0.281
- Secondary candidate: IET Software (Wiley), Scopus SJR 2025 Q2, SJR 0.428
- Re-verify quartile and scope on the Scopus Source List before submission.

## Distinct Contribution

Tier 3 is a design and replication study focused on constrained commodity hardware and reproducibility. It packages the metadata-first protocol so another team can reproduce the workflow on a low-memory laptop.

## Research Questions

1. Can the metadata-first protocol complete representative out-of-core transformations under a 4 GB memory ceiling?
2. How does the protocol behave across CSV and Parquet inputs and heterogeneous schemas?
3. What reproduction steps and failure modes appear when an independent operator follows the artifact package?

## Required New Evidence

- Portability runs at a 4 GB cap on constrained hardware.
- Mixed-format dataset evaluation including CSV and Parquet.
- Reproduction package with deterministic dataset generation and expected outputs.
- Operator walkthrough notes documenting setup and failure recovery.

## Measured Evidence and Status

The complete manuscript and compiled PDF are in this directory (`main.tex`, `main.pdf`). Measured evidence is stored in `benchmarks/results/portability_benchmarks.json` and `benchmarks/results/portability_expected_outputs.json`:

- Deterministic mixed dataset: 6,000 customers (CSV), 120,000 orders (CSV), 480,000 line items (Parquet), total 7.714 MB compressed, generated with seed 20261221.
- Four workloads (CSV aggregation, Parquet aggregation, three-table mixed join, filtered mixed join) completed under a 4,096 MB container memory cap with a 256 MB DuckDB limit, all verified against an independent Python oracle.
- Peak RSS ranged from 147.32 MB to 164.81 MB; wall-clock time ranged from 0.942 s to 1.047 s; measured spill was 0.0 MB at this scale.
- Schema payloads were 305 to 399 bytes (76 to 99 estimated tokens); profile payloads were 104 to 112 bytes (26 to 28 tokens).
- `scripts/sh/reproduce_tier3.sh` reruns the study, regenerates assets, and verifies the package; `OPERATOR_WALKTHROUGH.md` records setup, clean reproduction, and failure recovery.

Tables and figures are generated from the measured JSON with `benchmarks/analysis/generate_tier3_assets.py`. No live model endpoint is called; the protocol uses a deterministic replay gateway.
