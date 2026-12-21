# Response to Editors and Reviewers

**Manuscript Title:** A Deterministic, Metadata-Driven Agent Harness for Out-of-Core Local Data Engineering
**Authors:** I Putu Gede Gilang Teja Krishna, Sri Redjeki
**Target Venue:** Elsevier Journal of Systems and Software (JSS)
**Status:** Major Revision Response Letter

Dear Editors and Reviewers,

We thank the Reviewers for their critiques. In this revision every quantitative claim is reconciled with the committed measured artifact `benchmarks/results/comprehensive_benchmarks.json` and the implemented harness in `src/hexanna/`. Pre-measurement figures and unmeasured recovery claims have been removed.

### 1. Hardware, Scale Sizes, and Measurement Protocol

The experimental setup now reports the recorded hardware manifest exactly: Intel Core Ultra 5 115U (8 physical cores, 10 logical threads), 15,029.84 MB total RAM, Linux 7.0.0-48-generic x86_64, Python 3.11.18, containerized paths under `/app`, 2 GB DuckDB memory limit, and a 4096 MB per-cell process cap. The workload section reports measured Parquet sizes (189.02 MB, 973.52 MB, 1,975.33 MB) and exact `lineitem` row counts (6,001,215; 29,999,795; 59,986,052), separating nominal TPC-H scale factors from compressed physical sizes.

The protocol section states that each of the 36 cells runs once in a fresh child process with 10 ms RSS sampling and temporary-directory spill measurement. We also disclose that the performance matrix uses a deterministic scripted gateway rather than live remote endpoints.

### 2. Removal of Unmeasured Ablation and Multi-Model Claims

The previous revision reported first-shot accuracy, retry convergence, error taxonomy recovery rates, and cross-model endpoint results that are not present in the measured artifact. Those claims have been removed. The benchmark JSON marks ablation and error-taxonomy metrics as `not_measured`, and the results section reports that status explicitly. Fault-injection recovery is now cited as the distinct contribution of the companion reliability manuscript rather than claimed here.

### 3. Measured Results and Guardrail Evidence

The results section now reports only measured values: all 9 Hexanna cells completed, all 9 Pandas cells were terminated by the 4096 MB process cap, mean Hexanna peak RSS rose from 189.4 MB at SF-1 to 840.9 MB at SF-10 (peak 2,019.3 MB on Profile-C with 532.2 MB spill), mean overhead relative to raw DuckDB narrowed from +35.8% at SF-1 to +1.7% at SF-10, and estimated prompt tokens stayed within 2,278 to 2,458. Guardrail evidence is limited to the deterministic unit tests for the API-call, cyclic-call, consecutive-error, iteration, and timeout paths.

### 4. Architectural Alignment and Typographical Audit

Section 3 now matches the implemented metadata fields (non-null/null counts, distinct cardinalities, min/max boundaries), the actual `ResourcePolicy` constants (`max_api_calls=15`, `max_consecutive_identical_calls=3`, `max_consecutive_errors=4`, `max_iterations=10`, `absolute_max_iterations=20`, timeout 60 s), and the actual tool feedback behavior. Tables and figures are regenerated programmatically from measured JSON, and the response letter reflects the revised evidence.

Sincerely,
**The Authors**
I Putu Gede Gilang Teja Krishna
Sri Redjeki
*Faculty of Information Technology, Universitas Teknologi Digital Indonesia (UTDI)*
