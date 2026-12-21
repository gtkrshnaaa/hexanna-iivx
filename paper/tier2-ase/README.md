# Tier 2 Manuscript (Q2 Target): Automated Software Engineering

## Working Title

Bounded Autonomy: An Empirical Study of Failure Recovery and Loop Protection in Local LLM Data Engineering Agents

## Venue

- Primary target: Automated Software Engineering (Springer), Scopus SJR 2025 Q2, SJR 0.795
- Secondary candidate: Journal of Software: Evolution and Process (Wiley), Scopus SJR 2025 Q2, SJR 0.473
- Re-verify quartile and scope on the Scopus Source List before submission.

## Distinct Contribution

Tier 2 is an empirical reliability study, not a system performance paper. It evaluates how bounded local data agents fail and recover under controlled faults.

## Research Questions

1. What is the distribution of execution failures in bounded-memory SQL agent runs?
2. How quickly does self-healing dispatch converge across syntax, type, and empty-result faults?
3. When do circuit breakers trip, and what is their overhead on successful runs?
4. How do failure recovery rates differ across open-weight and commercial flash models?

## Required New Evidence

- Seeded fault-injection harness producing reproducible failure episodes.
- Error taxonomy with per-class recovery and convergence metrics.
- Circuit-breaker trip matrix under cyclic calls, consecutive errors, and API-call caps.
- Multi-model comparison using live endpoints or a documented deterministic replay corpus.

The measured performance matrix in `benchmarks/results/comprehensive_benchmarks.json` is background context only and must not be the primary evidence of this manuscript.

## Status

Scaffold only. Experiment design and manuscript authoring are not started.
