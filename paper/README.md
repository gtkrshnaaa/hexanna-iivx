# Manuscript Workspace: Three-Tier Publication Portfolio

One project, three independently reviewable manuscripts. Each tier has a distinct research question, distinct evidence, and a distinct target venue so that an early acceptance in any tier can anchor the master's thesis without duplicate-publication conflicts.

## Tier Matrix

| Tier | Directory | Working Title | Target Venue | Scopus Quartile (SJR 2025) | Core Contribution |
|------|-----------|---------------|--------------|----------------------------|-------------------|
| Q1 | `tier1-jss/` | A Deterministic, Metadata-Driven Agent Harness for Out-of-Core Local Data Engineering | Journal of Systems and Software (Elsevier) | Q1 in all three subject categories, SJR 0.950 | System architecture, metadata-first protocol, measured out-of-core matrix, formal O(1) wire-size argument |
| Q2 | `tier2-ase/` | Bounded Autonomy: An Empirical Study of Failure Recovery and Loop Protection in Local LLM Data Engineering Agents | Automated Software Engineering (Springer) | Q2 in Software, SJR 0.795 | Fault-injection study, error taxonomy, self-healing convergence, circuit-breaker reliability across models |
| Q3 | `tier3-ijseke/` | Metadata-First Querying for Out-of-Core Data Engineering on Commodity Laptops: Design, Protocol, and Replication | International Journal of Software Engineering and Knowledge Engineering (World Scientific) | Q3 in all four subject categories, SJR 0.281 | Portability and replication study on constrained laptops, protocol design, reproduction package |

Venue metrics were verified in December 2026 against Scimago Journal Rank 2025 and Scopus source data. Quartiles are recalculated annually and must be re-verified against the Scopus Source List before each submission. Alternative venues and secondary options are recorded in each tier README.

## Rules to Prevent Salami Slicing

1. Each tier asks a different research question and requires evidence that the other tiers do not report.
2. Each manuscript cites the companion manuscripts explicitly and discloses their status in the cover letter.
3. Text is written fresh per venue; no section is copied verbatim across tiers. Run a similarity check before every submission.
4. Tier 1 prose is reconciled with the measured JSON: every reported benchmark value, hardware detail, and protocol statement is grounded in `benchmarks/results/comprehensive_benchmarks.json` or committed source code, and ablation or error-taxonomy fields remain `not_measured` or delegated to the relevant companion tier. Tier 2 owns the live OpenCode Go model evidence.

## Shared Assets

- Measured performance evidence (Tier 1): `benchmarks/results/comprehensive_benchmarks.json` (36 cells x 3 repetitions, 108 runs)
- Measured reliability evidence (Tier 2): `benchmarks/results/reliability_benchmarks.json` (48 seeded replay episodes) and `benchmarks/results/reliability_live_benchmarks.json` (48 live OpenCode Go episodes)
- Measured portability evidence (Tier 3): `benchmarks/results/portability_benchmarks.json` and `benchmarks/results/portability_expected_outputs.json`
- Benchmark harness: `benchmarks/orchestrator.py`, `benchmarks/worker.py`, `benchmarks/profiling/process_runner.py`
- Reference corpus: `reference/q1/`, `reference/q2/`, `reference/q3/`
- Shared documentation: `paper/shared/README.md`
- Bibliography verification: every article or conference entry in the three `references.bib` files was verified against Crossref or arXiv metadata and carries a DOI; manuals, documentation, and companion records carry stable URLs or review notes.

## Build Commands

Compile all three manuscripts with the containerized Tectonic 0.17.0 toolchain, using 50 percent free host resource caps:

```bash
./scripts/sh/build_manuscripts.sh
```

The script builds `paper/Dockerfile.tectonic` into `hexanna-latex:local` when the image is absent and writes `main.pdf` in each tier directory.

Regenerate tier 1 figures and tables from measured results:

```bash
python3 benchmarks/analysis/generate_latex_plots.py
```

Regenerate tier 2 figures and tables from measured results:

```bash
python3 benchmarks/analysis/generate_tier2_assets.py
```

Run the seeded reliability study:

```bash
python benchmarks/reliability/run_reliability_study.py --memory-limit 256MB
```

Run the containerized Tier 3 portability replication package:

```bash
./scripts/sh/reproduce_tier3.sh
```

Regenerate tier 3 figures and tables from measured results:

```bash
python3 benchmarks/analysis/generate_tier3_assets.py
```
