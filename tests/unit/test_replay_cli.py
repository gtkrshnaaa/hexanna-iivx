import csv
import json
import os
import subprocess
import sys

from hexanna.adapters.llm.replay_gateway import ReplayGateway, ReplayTraceError
import pytest


def _write_csv(path):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["order_id", "status", "amount"])
        writer.writeheader()
        writer.writerows(
            [
                {"order_id": 1, "status": "paid", "amount": 12.5},
                {"order_id": 2, "status": "pending", "amount": 7.5},
                {"order_id": 3, "status": "paid", "amount": 20.0},
            ]
        )


def test_replay_gateway_from_file_rejects_missing_turns(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"turns": []}), encoding="utf-8")
    with pytest.raises(ReplayTraceError):
        ReplayGateway.from_file(str(path))


def test_replay_cli_recovers_from_syntax_error_with_real_tools(tmp_path):
    csv_path = tmp_path / "orders.csv"
    _write_csv(str(csv_path))
    output_path = tmp_path / "summary.parquet"
    trace_path = tmp_path / "trace.json"
    trace = {
        "objective": "Aggregate order totals by status with one syntax error",
        "model_profile": "unit-test-replay",
        "turns": [
            {
                "content": "Attempting malformed SQL.",
                "tool_calls": [
                    {
                        "id": "call_bad",
                        "name": "execute_out_of_core_sql",
                        "arguments": {
                            "query": f"SELEC status, sum(amount) FROM read_csv_auto('{csv_path}') GROUP BY status",
                            "output_path": str(output_path),
                        },
                    }
                ],
            },
            {
                "content": "Correcting syntax.",
                "tool_calls": [
                    {
                        "id": "call_good",
                        "name": "execute_out_of_core_sql",
                        "arguments": {
                            "query": (
                                f"SELECT status, sum(amount) AS total FROM read_csv_auto('{csv_path}') "
                                "GROUP BY status ORDER BY status"
                            ),
                            "output_path": str(output_path),
                        },
                    }
                ],
            },
            {"content": "Done.", "tool_calls": []},
        ],
    }
    trace_path.write_text(json.dumps(trace), encoding="utf-8")

    env = os.environ.copy()
    env["HOME"] = str(tmp_path)
    env["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    proc = subprocess.run(
        [
            sys.executable, "-m", "hexanna", "replay", str(trace_path),
            "--max-memory", "256MB", "--json",
        ],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "success"
    assert payload["iterations"] == 3
    assert payload["tool_errors"] == 1
    assert payload["replay"]["error_classes"] == ["syntax"]
    assert payload["replay"]["turns_consumed"] == 3
    assert output_path.exists() and os.path.getsize(output_path) > 0


def test_replay_cli_missing_trace_exits_with_trace_error(tmp_path):
    env = os.environ.copy()
    env["HOME"] = str(tmp_path)
    env["PYTHONPATH"] = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
    proc = subprocess.run(
        [sys.executable, "-m", "hexanna", "replay", str(tmp_path / "missing.json"), "--json"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 2
    assert "Replay trace error" in proc.stderr
