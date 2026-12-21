"""Execute one mixed-format portability workload through the real runtime."""

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.adapters.llm.replay_gateway import ReplayGateway
from hexanna.harness.runtime import HexannaRuntime
from hexanna.tools.out_of_core_sql import OutOfCoreSQLTool
from hexanna.tools.profile_sketcher import ProfileSketcherTool
from hexanna.tools.schema_inspector import SchemaInspectorTool
from benchmarks.portability.dataset import build_queries


def _primary_file(data_dir: str, workload_id: str) -> str:
    if workload_id == "parquet_aggregation":
        return os.path.join(data_dir, "line_items.parquet")
    return os.path.join(data_dir, "orders.csv")


def run_workload(
    workload_id: str,
    data_dir: str,
    output_path: str,
    memory_limit: str,
    threads: int = 2,
) -> Dict[str, Any]:
    query = build_queries(data_dir)[workload_id]
    primary = _primary_file(data_dir, workload_id)
    turns: List[Dict[str, Any]] = [
        {
            "content": "Inspect the primary dataset schema.",
            "tool_calls": [
                {
                    "id": "call_inspect",
                    "name": "inspect_dataset_schema",
                    "arguments": {"file_path": primary},
                }
            ],
        },
        {
            "content": "Execute the metadata-first out-of-core transformation.",
            "tool_calls": [
                {
                    "id": "call_sql",
                    "name": "execute_out_of_core_sql",
                    "arguments": {"query": query, "output_path": output_path},
                }
            ],
        },
        {"content": "Workload complete.", "tool_calls": []},
    ]
    if os.path.exists(output_path):
        os.remove(output_path)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    temp_directory = os.environ.get("HEXANNA_TEMP_DIR") or os.path.join(
        os.path.dirname(output_path), "duckdb_tmp"
    )
    engine = DuckDBAdapter(
        memory_limit=memory_limit,
        temp_directory=temp_directory,
        threads=threads,
    )
    gateway = ReplayGateway(
        turns,
        model_profile="portability-replay",
        objective=f"Portability workload {workload_id}",
    )
    runtime = HexannaRuntime(
        llm_gateway=gateway,
        tools=[
            SchemaInspectorTool(engine),
            OutOfCoreSQLTool(engine),
            ProfileSketcherTool(engine),
        ],
    )
    started = time.perf_counter()
    try:
        state = runtime.run(
            f"Run mixed-format workload {workload_id}",
            max_iterations=10,
            session_id=f"portability-{workload_id}",
        )
    finally:
        elapsed = time.perf_counter() - started
        engine.close()

    error_steps = [
        step["output"]
        for step in state.history
        if isinstance(step.get("output"), dict) and "error" in step["output"]
    ]
    sql_steps = [
        step["output"]
        for step in state.history
        if isinstance(step.get("output"), dict)
        and step.get("tool") == "execute_out_of_core_sql"
        and "error" not in step["output"]
    ]
    status = "success"
    error = None
    if error_steps or not state.completed or not sql_steps:
        status = "failed"
        error = error_steps[0].get("error") if error_steps else "workload did not complete"

    result = sql_steps[-1] if sql_steps else {}
    return {
        "status": status,
        "error": error,
        "workload_id": workload_id,
        "output_path": output_path,
        "output_exists": os.path.exists(output_path),
        "output_size_bytes": os.path.getsize(output_path) if os.path.exists(output_path) else 0,
        "temp_directory": temp_directory,
        "rows_written": result.get("rows_written"),
        "iterations": state.iteration,
        "api_calls": state.api_calls,
        "prompt_tokens": gateway.prompt_tokens,
        "completion_tokens": gateway.completion_tokens,
        "worker_wall_sec": round(elapsed, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute one portability workload cell.")
    parser.add_argument("--workload", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--memory-limit", default="256MB")
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    try:
        payload = run_workload(
            args.workload,
            args.data_dir,
            args.output,
            args.memory_limit,
            threads=args.threads,
        )
    except BaseException as exc:  # noqa: BLE001 - status is serialized for the parent monitor
        payload = {
            "status": "failed",
            "error": f"{type(exc).__name__}: {exc}",
            "workload_id": args.workload,
        }
    print(json.dumps(payload), flush=True)
    sys.exit(0)


if __name__ == "__main__":
    main()
