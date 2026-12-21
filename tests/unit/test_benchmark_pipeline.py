import json
import math
import os

import duckdb
import pytest

from benchmarks.analysis.generate_latex_plots import generate_publication_assets
from benchmarks.orchestrator import (
    aggregate_experiments,
    describe_dataset,
    parse_scales,
    scale_label,
)
from benchmarks.profiling.process_runner import run_measured_worker


def _create_lineitem(directory):
    path = os.path.join(str(directory), "lineitem.parquet")
    conn = duckdb.connect()
    conn.execute(
        f"""
        COPY (
            SELECT
                DATE '1994-06-15' AS l_shipdate,
                100.0 AS l_extendedprice,
                0.06 AS l_discount,
                10.0 AS l_quantity
            FROM range(100)
        ) TO '{path}' (FORMAT PARQUET);
        """
    )
    conn.close()
    return path


def test_parse_scales_and_labels():
    assert parse_scales("1,5,10") == [1.0, 5.0, 10.0]
    assert scale_label(1.0) == "SF-1 (1 GB)"


def test_aggregate_experiments_reports_mean_std_and_ci():
    records = []
    for repetition, wall in ((1, 1.0), (2, 2.0), (3, 3.0)):
        records.append(
            {
                "scale_factor": 1.0,
                "scale_label": "SF-1 (1 GB)",
                "profile": "Profile-A (Scan/Agg)",
                "profile_key": "a",
                "system": "Hexanna IIVX",
                "system_key": "hexanna",
                "repetition": repetition,
                "peak_rss_mb": float(100 * repetition),
                "wall_clock_sec": wall,
                "disk_spill_mb": 0.0,
                "prompt_tokens": 2000,
                "completion_tokens": 200,
                "status": "success",
            }
        )
    aggregates = aggregate_experiments(records)
    assert len(aggregates) == 1
    agg = aggregates[0]
    assert agg["runs"] == 3
    assert agg["successes"] == 3
    assert agg["statuses"] == {"success": 3}
    assert agg["peak_rss_mb"]["mean"] == pytest.approx(200.0)
    assert agg["peak_rss_mb"]["std"] == pytest.approx(100.0)
    assert agg["wall_clock_sec"]["mean"] == pytest.approx(2.0)
    assert agg["wall_clock_sec"]["std"] == pytest.approx(1.0)
    assert agg["wall_clock_sec"]["ci95"] == pytest.approx(4.303 / math.sqrt(3), rel=1e-3)
    assert agg["prompt_tokens"]["mean"] == pytest.approx(2000.0)


def test_describe_dataset_counts_rows(tmp_path):
    _create_lineitem(tmp_path)
    info = describe_dataset(str(tmp_path), 1.0)
    assert info["lineitem_rows"] == 100
    assert info["total_parquet_bytes"] > 0


def test_measured_worker_executes_raw_duckdb(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    _create_lineitem(data_dir)
    output_path = str(tmp_path / "out.parquet")
    temp_dir = str(tmp_path / "tmp")

    measured = run_measured_worker(
        system="raw_duckdb",
        profile="a",
        data_dir=str(data_dir),
        output_path=output_path,
        temp_dir=temp_dir,
        memory_limit="512MB",
        memory_cap_mb=2048,
        timeout_sec=60.0,
    )

    assert measured.status == "success"
    assert measured.peak_rss_mb > 0
    assert measured.wall_clock_sec > 0
    assert measured.output_rows == 1
    assert os.path.exists(output_path)


def test_generate_assets_from_measured_json(tmp_path):
    results = {
        "experiments": [
            {
                "scale_factor": 1.0,
                "system": "Hexanna IIVX",
                "profile": "Profile-A (Scan/Agg)",
                "peak_rss_mb": 123.4,
                "wall_clock_sec": 1.25,
                "disk_spill_mb": 0.0,
                "prompt_tokens": 456,
                "completion_tokens": 12,
                "status": "success",
            },
            {
                "scale_factor": 1.0,
                "system": "Raw DuckDB (Zero-LLM)",
                "profile": "Profile-A (Scan/Agg)",
                "peak_rss_mb": 110.0,
                "wall_clock_sec": 1.0,
                "disk_spill_mb": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "status": "success",
            },
        ],
        "ablation": {"status": "not_measured", "reason": "pending live run"},
    }
    results_path = tmp_path / "results.json"
    results_path.write_text(json.dumps(results))
    figures_dir = tmp_path / "figures"
    tables_dir = tmp_path / "tables"

    generate_publication_assets(str(results_path), str(figures_dir), str(tables_dir))

    table1 = (tables_dir / "table1_performance_matrix.tex").read_text()
    assert "123.4" in table1
    assert "Hexanna IIVX" in table1
    assert "pending live run" in (tables_dir / "table3_ablation_and_errors.tex").read_text()
    for name in (
        "memory_comparison_plot.pdf",
        "latency_comparison_plot.pdf",
        "token_invariance_plot.pdf",
    ):
        assert (figures_dir / name).stat().st_size > 0
