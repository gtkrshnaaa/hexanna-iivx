import csv
import json
import os
import subprocess
import sys

import duckdb
import pytest

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.adapters.engine.dataset_readers import dataset_expression
from hexanna.domain.exceptions import HexannaDomainException


def _create_csv(path, rows, fieldnames):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


@pytest.fixture
def mixed_inputs(tmp_path):
    csv_path = _create_csv(
        tmp_path / "orders.csv",
        [
            {"order id": 1, "customer_id": 10, "status": "paid", "amount": 12.5},
            {"order id": 2, "customer_id": 11, "status": "pending", "amount": 7.5},
            {"order id": 3, "customer_id": 10, "status": "paid", "amount": 20.0},
            {"order id": 4, "customer_id": 11, "status": "paid", "amount": 5.0},
        ],
        ["order id", "customer_id", "status", "amount"],
    )
    parquet_path = str(tmp_path / "customers.parquet")
    conn = duckdb.connect()
    conn.execute(
        f"""
        COPY (
            SELECT * FROM (VALUES (10, 'north'), (11, 'south')) AS customers(customer_id, region)
        ) TO '{parquet_path}' (FORMAT PARQUET);
        """
    )
    conn.close()
    return csv_path, parquet_path


def test_dataset_expression_rejects_unknown_extension(tmp_path):
    with pytest.raises(ValueError):
        dataset_expression(str(tmp_path / "data.txt"))


def test_csv_metadata_and_profile_handle_spaces_in_column(mixed_inputs):
    csv_path, _parquet_path = mixed_inputs
    adapter = DuckDBAdapter(memory_limit="256MB")
    try:
        metadata = adapter.inspect_metadata(csv_path)
        assert metadata.file_format == "csv"
        assert metadata.row_count == 4
        assert [col.name for col in metadata.columns] == ["order id", "customer_id", "status", "amount"]

        sketch = adapter.compute_summary_sketches(csv_path, "order id")
        assert sketch["non_null_count"] == 4
        assert sketch["null_count"] == 0
        assert sketch["min_val"] == 1
        assert sketch["max_val"] == 4
    finally:
        adapter.close()


def test_mixed_csv_parquet_join_streams_to_parquet(mixed_inputs, tmp_path):
    csv_path, parquet_path = mixed_inputs
    output_path = str(tmp_path / "paid_by_region.parquet")
    adapter = DuckDBAdapter(memory_limit="256MB")
    try:
        query = f"""
            SELECT c.region, count(*) AS paid_orders, sum(o.amount) AS revenue
            FROM '{csv_path}' o
            JOIN read_parquet('{parquet_path}') c ON o.customer_id = c.customer_id
            WHERE o.status = 'paid'
            GROUP BY c.region
            ORDER BY c.region
        """
        result = adapter.execute_out_of_core_query(query, output_path)
        assert result["status"] == "success"
        assert result["rows_written"] == 2

        exported = adapter._conn.execute(
            f"SELECT region, paid_orders, revenue FROM '{output_path}' ORDER BY region"
        ).fetchall()
        assert exported == [("north", 2, 32.5), ("south", 1, 5.0)]
    finally:
        adapter.close()


def test_unsupported_format_raises_domain_error(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("not a dataset", encoding="utf-8")
    adapter = DuckDBAdapter(memory_limit="256MB")
    try:
        with pytest.raises(HexannaDomainException):
            adapter.inspect_metadata(str(path))
    finally:
        adapter.close()


def test_doctor_cli_json_reports_capabilities_without_secrets(tmp_path):
    env = os.environ.copy()
    env["HOME"] = str(tmp_path)
    env["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    env["LLM_API_KEY"] = "sk-doctor-secret-should-not-leak"
    proc = subprocess.run(
        [sys.executable, "-m", "hexanna", "doctor", "--json", "--max-memory", "1GB"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["status"] == "ok"
    assert report["runtime"]["memory_limit"] == "1GB"
    assert report["credentials"]["api_key_configured"] is True
    assert report["credentials"]["secrets_redacted"] is True
    assert "csv" in report["runtime"]["supported_formats"]
    assert "sk-doctor-secret-should-not-leak" not in proc.stdout
    assert report["runtime"]["temp_directory"]["writable"] is True


def test_inspect_cli_accepts_csv_and_memory_flag(mixed_inputs):
    csv_path, _parquet_path = mixed_inputs
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    proc = subprocess.run(
        [sys.executable, "-m", "hexanna", "inspect", csv_path, "--max-memory", "256MB"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["total_rows"] == 4
    assert payload["columns"][0]["name"] == "order id"


def test_inspect_and_profile_missing_file_report_clean_error(tmp_path):
    env = os.environ.copy()
    env["HOME"] = str(tmp_path)
    env["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    missing = str(tmp_path / "missing.csv")
    inspect_proc = subprocess.run(
        [sys.executable, "-m", "hexanna", "inspect", missing],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert inspect_proc.returncode == 1
    assert "[ERROR] Inspection failed:" in inspect_proc.stderr
    assert "Traceback" not in inspect_proc.stderr
    profile_proc = subprocess.run(
        [sys.executable, "-m", "hexanna", "profile", missing, "amount"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert profile_proc.returncode == 1
    assert "[ERROR] Profile failed:" in profile_proc.stderr
    assert "Traceback" not in profile_proc.stderr
