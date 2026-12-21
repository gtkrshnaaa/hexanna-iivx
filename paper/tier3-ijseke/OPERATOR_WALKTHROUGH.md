# Operator Walkthrough: Tier 3 Portability Replication Package

This note records an author-conducted walkthrough of the Tier 3 reproduction package in a fresh container. It is not an independent human-subject trial. The walkthrough covers setup, a clean reproduction run, CLI metadata operations, and recovery from two common operator errors.

## 1. Setup and Clean Reproduction

Prerequisites: Docker, an existing `hexanna-dev:local` image (or the script builds it from the repository `Dockerfile`), and enough host headroom for the 4 GB study cap. The script samples `/proc/meminfo` and requires at least half of free host RAM to cover 4,096 MB, and requires at least two logical cores in the 50 percent CPU budget. On the observed host, `MemAvailable` was 9,521 MB, giving 4,760 MB of 50 percent headroom and permitting the 4,096 MB container cap.

Command executed from the repository root:

```bash
./scripts/sh/reproduce_tier3.sh
```

Observed output summary:

```text
[*] Host free RAM: 9521 MB; 50% headroom: 4760 MB; container cap: 4096 MB; CPUs: 2
[*] csv_aggregation: status=success rss=155.07MB wall=1.0389s verified=True
[*] parquet_aggregation: status=success rss=147.32MB wall=0.942s verified=True
[*] three_table_mixed_join: status=success rss=163.96MB wall=1.0097s verified=True
[*] filtered_mixed_aggregation: status=success rss=164.81MB wall=1.0467s verified=True
[*] Expected outputs written to benchmarks/results/portability_expected_outputs.json
{
  "verified": true,
  "failures": [],
  "workloads": 4,
  "expected_outputs_sha256": "3f36eebd6f91a10a4713dcfda2a35e4eba61820eb4e7109202c454a6fea44566",
  "container_memory_limit_mb": 4096.0
}
[OK] Tier 3 portability reproduction package verified.
```

The script wrote `benchmarks/results/portability_benchmarks.json` and `benchmarks/results/portability_expected_outputs.json`, regenerated the Tier 3 tables and figures from the measured JSON, and exited with status 0. The results JSON records the expected-output digest and a detected container memory limit of 4,096.0 MB.

## 2. CLI Smoke Walkthrough and Failure Recovery

A second fresh container run generated the deterministic dataset under `/tmp/tier3_operator_walkthrough` with the same default parameters (6,000 customers, 120,000 orders, 480,000 line items), then exercised the CLI without network access. Commands were executed inside the 4 GB, two-CPU container with `PYTHONPATH=/app/src:/app`.

### 2.1 Environment Diagnosis and Valid Metadata Inspection

```bash
python3 -m hexanna doctor --max-memory 256MB --json
python3 -m hexanna inspect /tmp/tier3_operator_walkthrough/dataset/orders.csv --max-memory 256MB
python3 -m hexanna profile /tmp/tier3_operator_walkthrough/dataset/orders.csv status --max-memory 256MB
```

Observed results: doctor returned status `ok` with a 256 MB DuckDB memory limit and host hardware telemetry; schema inspection returned 120,000 rows and five columns (`order_id`, `customer_id`, `order_date`, `status`, `amount`); column profiling returned `non_null_count=120000`, `null_count=0`, `approx_distinct=4`, `min_val="cancelled"`, and `max_val="refunded"`.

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

returned status `success`, wrote four rows to `out.parquet` (449 bytes), and an independent Parquet read confirmed that the artifact exists with four rows. The dispatcher-level probes in the measured JSON also recorded a `schema` error class with a recovery hint for the wrong-column query and a successful corrected count query.

## 3. Reproduction Checklist

1. Confirm Docker is available and host free-memory 50 percent headroom is at least 4,096 MB.
2. Run `./scripts/sh/reproduce_tier3.sh` and check that `verify_package.py` exits 0 with `verified: true` and four workloads.
3. Compare the expected-output digest `3f36eebd6f91a10a4713dcfda2a35e4eba61820eb4e7109202c454a6fea44566` with the committed `benchmarks/results/portability_expected_outputs.json`.
4. For manual inspection, generate a dataset with `benchmarks.portability.dataset.generate_mixed_dataset` and run `hexanna inspect`, `hexanna profile`, and `hexanna query` as shown above.
5. Treat the zero-spill result as scale-specific: the compressed dataset is 7.714 MB and did not exceed the 256 MB DuckDB buffer limit.
