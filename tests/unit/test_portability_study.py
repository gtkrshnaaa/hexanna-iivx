import json
import os

from benchmarks.portability.dataset import (
    generate_mixed_dataset,
    dataset_manifest,
)
from benchmarks.portability.runner import run_study
from benchmarks.portability.verify_package import verify_package
from benchmarks.portability.workload_worker import run_workload


def test_mixed_dataset_generation_is_deterministic(tmp_path):
    first = dataset_manifest(
        generate_mixed_dataset(
            str(tmp_path / "first"), customers=40, orders=200, items_per_order=4
        )
    )
    second = dataset_manifest(
        generate_mixed_dataset(
            str(tmp_path / "second"), customers=40, orders=200, items_per_order=4
        )
    )
    assert first["files"] == second["files"]
    assert [item["name"] for item in first["files"]] == [
        "customers.csv",
        "orders.csv",
        "line_items.parquet",
    ]
    assert first["orders_rows"] == 200
    assert first["line_items_rows"] == 800
    for item in first["files"]:
        assert len(item["sha256"]) == 64
        assert item["size_bytes"] > 0


def test_portability_workload_uses_configured_temp_directory(tmp_path, monkeypatch):
    dataset_dir = tmp_path / "dataset"
    generate_mixed_dataset(
        str(dataset_dir), customers=40, orders=200, items_per_order=4
    )
    configured_temp = str(tmp_path / "custom_duckdb_tmp")
    monkeypatch.setenv("HEXANNA_TEMP_DIR", configured_temp)
    result = run_workload(
        "csv_aggregation",
        str(dataset_dir),
        str(tmp_path / "out.parquet"),
        memory_limit="256MB",
        threads=1,
    )
    assert result["status"] == "success"
    assert result["temp_directory"] == configured_temp


def test_portability_study_verifies_mixed_format_workloads(tmp_path):
    output_path = tmp_path / "portability.json"
    expected_path = tmp_path / "expected.json"
    results = run_study(
        str(output_path),
        str(expected_path),
        work_root=str(tmp_path / "work"),
        memory_limit="256MB",
        memory_limits=["256MB", "64MB"],
        customers_rows=40,
        orders_rows=200,
        items_per_order=4,
    )
    assert output_path.exists()
    assert expected_path.exists()
    loaded = json.loads(output_path.read_text(encoding="utf-8"))
    expected = json.loads(expected_path.read_text(encoding="utf-8"))

    assert loaded["metadata"]["process_cap_mb"] == 4096
    assert loaded["metadata"]["memory_limit"] == "256MB"
    assert loaded["metadata"]["memory_limits"] == ["256MB", "64MB"]
    assert loaded["metadata"]["live_model_endpoints"]["status"] == "not_measured"
    assert loaded["metadata"]["dataset"]["orders_rows"] == 200
    assert loaded["metadata"]["dataset"]["line_items_rows"] == 800
    assert len(loaded["metadata"]["dataset"]["files"]) == 3

    assert len(loaded["metadata_inspections"]) == 3
    formats = {item["file"]: item["format"] for item in loaded["metadata_inspections"]}
    assert formats == {
        "customers.csv": "csv",
        "orders.csv": "csv",
        "line_items.parquet": "parquet",
    }
    for item in loaded["metadata_inspections"]:
        assert item["rows"] > 0
        assert item["schema_bytes"] > 0
        assert item["schema_token_estimate"] > 0
        assert item["profile_bytes"] > 0
        assert item["profile_token_estimate"] > 0

    assert list(expected["workloads"].keys()) == [
        "csv_aggregation",
        "parquet_aggregation",
        "three_table_mixed_join",
        "filtered_mixed_aggregation",
    ]
    assert len(loaded["workloads"]) == 8
    for item in loaded["workloads"]:
        assert item["status"] == "success", item
        assert item["verified"] is True, item
        assert item["verification"]["digest_match"] is True
        assert item["verification"]["expected_row_count"] > 0
        assert item["output_exists"] is True
        assert item["peak_rss_mb"] > 0
        assert item["peak_rss_mb"] < 4096
        assert item["wall_clock_sec"] > 0
        assert item["prompt_tokens"] > 0
        assert item["memory_limit"] in ("256MB", "64MB")
        expected_entry = expected["workloads"][item["workload_id"]]
        assert item["verification"]["actual_digest"] == expected_entry["digest"]
    assert {item["workload_id"] for item in loaded["workloads"]} == set(
        expected["workloads"].keys()
    )

    probes = {item["probe"]: item for item in loaded["failure_probes"]}
    assert probes["missing_dataset_path"]["error_present"] is True
    assert probes["missing_dataset_path"]["recovery_hint_present"] is True
    assert probes["wrong_column_query"]["error_present"] is True
    assert probes["wrong_column_query"]["error_class"] == "schema"
    assert probes["corrected_query_after_schema_error"]["status"] == "success"
    assert probes["corrected_query_after_schema_error"]["rows_written"] == 1
    assert probes["corrected_query_after_schema_error"]["output_exists"] is True

    report = verify_package(str(output_path), str(expected_path))
    assert report["verified"] is True, report
    assert report["workloads"] == 4
    assert report["measurements"] == 8
    assert report["memory_limits"] == ["256MB", "64MB"]
