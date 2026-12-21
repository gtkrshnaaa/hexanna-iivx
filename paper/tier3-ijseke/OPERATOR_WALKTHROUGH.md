# Operator Walkthrough: Tier 3 Portability Replication Package

This note records an author-conducted walkthrough of the Tier 3 reproduction package in a fresh container. It is not an independent human-subject trial. The walkthrough covers setup, a clean reproduction run under the 4 GB memory cap, CLI metadata operations, and recovery from two common operator errors.

## 1. Setup and Clean Reproduction

Prerequisites: Docker, an existing `hexanna-dev:local` image (or the script builds it from the repository `Dockerfile`), and enough host headroom for the 4 GB study cap. The script samples `/proc/meminfo` and requires at least half of free host RAM to cover 4,096 MB, and requires at least two logical cores in the 50 percent CPU budget. On the observed host, `MemAvailable` was 10,325 MB, giving 5,162 MB of 50 percent headroom and permitting the 4,096 MB container cap.

Command executed from the repository root:

```bash
./scripts/sh/reproduce_tier3.sh
```

Observed output summary:

```text
[*] Host free RAM: 10325 MB; 50% headroom: 5162 MB; container cap: 4096 MB; CPUs: 2
[*] Wrote portability results to benchmarks/results/portability_benchmarks.json
[*] 256MB csv_aggregation: status=success rss=164.62MB wall=0.9913s spill=0.0MB verified=True
[*] 256MB parquet_aggregation: status=success rss=149.79MB wall=0.6784s spill=0.0MB verified=True
[*] 256MB three_table_mixed_join: status=success rss=196.56MB wall=0.8615s spill=0.0MB verified=True
[*] 256MB filtered_mixed_aggregation: status=success rss=178.78MB wall=0.846s spill=0.0MB verified=True
[*] 64MB csv_aggregation: status=success rss=164.41MB wall=0.7767s spill=0.0MB verified=True
[*] 64MB parquet_aggregation: status=success rss=149.28MB wall=0.7053s spill=0.0MB verified=True
[*] 64MB three_table_mixed_join: status=success rss=209.16MB wall=0.922s spill=13.38MB verified=True
[*] 64MB filtered_mixed_aggregation: status=success rss=177.99MB wall=0.7864s spill=0.0MB verified=True
[*] Expected outputs written to benchmarks/results/portability_expected_outputs.json
{
  "verified": true,
  "failures": [],
  "workloads": 4,
  "measurements": 8,
  "memory_limits": ["256MB", "64MB"],
  "expected_outputs_sha256": "6c1c9cd864edd0c2ae045d0a822694652fa0e1a8fbe7551bc2e3585c9901ff3d",
  "container_memory_limit_mb": 4096.0
}
[OK] Tier 3 portability reproduction package verified.
```

The script wrote `benchmarks/results/portability_benchmarks.json` and `benchmarks/results/portability_expected_outputs.json`, regenerated the Tier 3 tables and figures from the measured JSON, and exited with status 0. The results JSON records the expected-output digest and a detected container memory limit of 4,096.0 MB.

## 2. CLI Smoke Walkthrough and Failure Recovery

A second fresh container run generated the deterministic dataset under `/tmp/tier3_operator_walkthrough` with the stress parameters (12,000 customers, 480,000 orders, 1,920,000 line items, total 29.06 MB), then exercised the CLI without network access. Commands were executed inside the 4 GB, two-CPU container with `PYTHONPATH=/app/src:/app`.

### 2.1 Environment Diagnosis and Valid Metadata Inspection

```bash
python3 -m hexanna doctor --max-memory 256MB --json
python3 -m hexanna inspect /tmp/tier3_operator_walkthrough/dataset/orders.csv --max-memory 256MB
python3 -m hexanna profile /tmp/tier3_operator_walkthrough/dataset/orders.csv status --max-memory 256MB
```

Observed results: doctor returned status `ok` with a 256 MB DuckDB memory limit and host hardware telemetry; schema inspection returned 480,000 rows and five columns (`order_id`, `customer_id`, `order_date`, `status`, `amount`); column profiling returned `non_null_count=480000`, `null_count=0`, `approx_distinct=4`, `min_val="cancelled"`, and `max_val="refunded"`.

### 2.2 Failure Mode: Missing Dataset Path

```bash
python3 -m hexanna inspect /tmp/tier3_operator_walkthrough/dataset/missing_orders.csv --max-memory 256MB
```

Observed result: process exited with status 1 and printed a single structured error line without a traceback:

```text
[ERROR] Inspection failed: Dataset path not found: /tmp/tier3_operator_walkthrough/dataset/missing_orders.csv
```

Recovery action: verify the path with `ls` or `hexanna doctor`, then rerun the command against the existing file. Rerunning with `orders.csv` returned the schema described in Section 2.1.

### 2.3 Failure Mode: Wrong Column Name in a Query

```bash
python3 -m hexanna query \
  'SELECT missing_column FROM read_csv_auto("/tmp/tier3_operator_walkthrough/dataset/orders.csv", header=true)' \
  /tmp/tier3_operator_walkthrough/bad.parquet --max-memory 256MB
```

Observed result: process exited with status 1 and printed:

```text
[ERROR] Query execution failed: Binder Error: Referenced column "missing_column" not found in FROM clause!
Candidate bindings: "amount"
```

Recovery action: inspect the dataset schema or profile and replace the column reference. The corrected query:

```bash
python3 -m hexanna query \
  'SELECT status, COUNT(*) AS order_count FROM read_csv_auto("/tmp/tier3_operator_walkthrough/dataset/orders.csv", header=true) GROUP BY status ORDER BY status' \
  /tmp/tier3_operator_walkthrough/out.parquet --max-memory 256MB --json
```

returned status `success`, wrote four rows to `out.parquet` (451 bytes), and an independent Parquet read confirmed that the artifact exists with four rows. The dispatcher-level probes in the measured JSON also recorded a `schema` error class with a recovery hint for the wrong-column query and a successful corrected count query.

## 3. Reproduction Checklist

1. Confirm Docker is available and host free-memory 50 percent headroom is at least 4,096 MB.
2. Run `./scripts/sh/reproduce_tier3.sh` and check that `verify_package.py` exits 0 with `verified: true`, four workloads, and eight measurements across the 256 MB and 64 MB limits.
3. Compare the expected-output digest `6c1c9cd864edd0c2ae045d0a822694652fa0e1a8fbe7551bc2e3585c9901ff3d` with the committed `benchmarks/results/portability_expected_outputs.json`.
4. Confirm the tight 64 MB three-table join reports non-zero spill (13.38 MB in the measured run) while the baseline 256 MB condition reports zero spill.
5. For manual inspection, generate the stress dataset with `benchmarks.portability.dataset.generate_mixed_dataset(..., customers=12000, orders=480000, items_per_order=4)` and run `hexanna inspect`, `hexanna profile`, and `hexanna query` as shown above.
