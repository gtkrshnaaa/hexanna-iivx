"""Run the Tier 3 mixed-format portability and replication study."""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional

import psutil
import pyarrow.parquet as pq

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.harness.dispatcher import ToolDispatcher
from hexanna.tools.out_of_core_sql import OutOfCoreSQLTool
from hexanna.tools.profile_sketcher import ProfileSketcherTool
from hexanna.tools.schema_inspector import SchemaInspectorTool
from benchmarks.orchestrator import collect_hardware_manifest
from benchmarks.portability.dataset import (
    DEFAULT_CUSTOMERS,
    DEFAULT_ITEMS_PER_ORDER,
    DEFAULT_ORDERS,
    DEFAULT_SEED,
    WORKLOAD_IDS,
    build_queries,
    compute_expected_outputs,
    dataset_manifest,
    generate_mixed_dataset,
    normalize_rows,
    rows_digest,
    write_expected_outputs,
)

PROFILE_COLUMNS = {
    "customers.csv": "segment",
    "orders.csv": "status",
    "line_items.parquet": "product_category",
}

WORKLOAD_DESCRIPTIONS = {
    "csv_aggregation": "CSV-only scan and aggregation over orders.csv",
    "parquet_aggregation": "Parquet-only scan and aggregation over line_items.parquet",
    "three_table_mixed_join": "Three-table cross-format join over CSV and Parquet inputs",
    "filtered_mixed_aggregation": "Filtered cross-format join with date and status predicates",
}


def _directory_size_bytes(path: str) -> int:
    total = 0
    if not os.path.isdir(path):
        return 0
    for root, _dirs, files in os.walk(path):
        for filename in files:
            try:
                total += os.path.getsize(os.path.join(root, filename))
            except OSError:
                continue
    return total


def _parse_worker_payload(stdout: str) -> Optional[Dict[str, Any]]:
    for line in reversed((stdout or "").strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    return None


def _kill_process_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        try:
            proc.kill()
        except OSError:
            pass


def _read_cgroup_limits() -> Dict[str, Any]:
    memory_limit_mb = None
    for path in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                raw = handle.read().strip()
        except OSError:
            continue
        if raw == "max":
            break
        try:
            value = int(raw)
        except ValueError:
            continue
        if value < (1 << 50):
            memory_limit_mb = round(value / (1024 * 1024), 2)
        break
    cpu_max = None
    try:
        with open("/sys/fs/cgroup/cpu.max", "r", encoding="utf-8") as handle:
            cpu_max = handle.read().strip()
    except OSError:
        pass
    return {"memory_limit_mb": memory_limit_mb, "cpu_max": cpu_max}


def _run_isolated_workload(
    workload_id: str,
    data_dir: str,
    output_path: str,
    temp_dir: str,
    memory_limit: str,
    process_cap_mb: int,
    timeout_sec: float,
    threads: int,
) -> Dict[str, Any]:
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    env = os.environ.copy()
    env["HEXANNA_TEMP_DIR"] = temp_dir
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = f"{SRC_DIR}:{REPO_ROOT}" + (
        f":{env['PYTHONPATH']}" if env.get("PYTHONPATH") else ""
    )
    cmd = [
        sys.executable,
        "-m",
        "benchmarks.portability.workload_worker",
        "--workload",
        workload_id,
        "--data-dir",
        data_dir,
        "--output",
        output_path,
        "--memory-limit",
        memory_limit,
        "--threads",
        str(threads),
    ]
    started = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        cwd=REPO_ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    peak_rss_mb = 0.0
    peak_spill_mb = 0.0
    killed_reason = None
    last_spill_check = 0.0
    try:
        ps_proc = psutil.Process(proc.pid)
    except psutil.NoSuchProcess:
        ps_proc = None
    while proc.poll() is None:
        elapsed = time.perf_counter() - started
        if ps_proc is not None:
            try:
                rss_mb = ps_proc.memory_info().rss / (1024 * 1024)
                peak_rss_mb = max(peak_rss_mb, rss_mb)
                if rss_mb > process_cap_mb:
                    killed_reason = "OOM_KILLED"
                    _kill_process_group(proc)
                    break
            except psutil.NoSuchProcess:
                ps_proc = None
        if elapsed > timeout_sec:
            killed_reason = "timeout"
            _kill_process_group(proc)
            break
        if elapsed - last_spill_check >= 0.05:
            peak_spill_mb = max(
                peak_spill_mb, _directory_size_bytes(temp_dir) / (1024 * 1024)
            )
            last_spill_check = elapsed
        time.sleep(0.01)
    try:
        stdout, stderr = proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        _kill_process_group(proc)
        stdout, stderr = proc.communicate(timeout=10)
    wall_clock_sec = time.perf_counter() - started
    payload = _parse_worker_payload(stdout)
    shutil.rmtree(temp_dir, ignore_errors=True)

    status = "failed"
    error = None
    if killed_reason is not None:
        status = killed_reason
        error = f"Worker terminated by monitor: {killed_reason}"
    elif payload is None:
        error = (stderr or stdout or "worker produced no JSON payload").strip()[-500:]
    else:
        status = payload.get("status", "failed")
        error = payload.get("error")

    return {
        "status": status,
        "error": error,
        "peak_rss_mb": round(peak_rss_mb, 2),
        "wall_clock_sec": round(wall_clock_sec, 4),
        "disk_spill_mb": round(peak_spill_mb, 2),
        "output_path": output_path,
        "output_exists": os.path.exists(output_path),
        "output_size_bytes": os.path.getsize(output_path) if os.path.exists(output_path) else 0,
        "rows_written": payload.get("rows_written") if payload else None,
        "iterations": payload.get("iterations") if payload else None,
        "api_calls": payload.get("api_calls") if payload else None,
        "prompt_tokens": payload.get("prompt_tokens", 0) if payload else 0,
        "completion_tokens": payload.get("completion_tokens", 0) if payload else 0,
        "worker_wall_sec": payload.get("worker_wall_sec") if payload else None,
        "exit_code": proc.returncode,
    }


def _measure_metadata(data_dir: str, memory_limit: str, work_dir: str, threads: int) -> List[Dict[str, Any]]:
    engine = DuckDBAdapter(
        memory_limit=memory_limit,
        temp_directory=os.path.join(work_dir, "metadata_tmp"),
        threads=threads,
    )
    inspector = SchemaInspectorTool(engine)
    sketcher = ProfileSketcherTool(engine)
    records: List[Dict[str, Any]] = []
    try:
        for filename in ("customers.csv", "orders.csv", "line_items.parquet"):
            path = os.path.join(data_dir, filename)
            started = time.perf_counter()
            schema = inspector.execute(path)
            schema_ms = (time.perf_counter() - started) * 1000.0
            schema_payload = json.dumps(schema, sort_keys=True)
            column = PROFILE_COLUMNS[filename]
            started = time.perf_counter()
            profile = sketcher.execute(path, column)
            profile_ms = (time.perf_counter() - started) * 1000.0
            profile_payload = json.dumps(profile, sort_keys=True)
            records.append(
                {
                    "file": filename,
                    "format": filename.rsplit(".", 1)[-1],
                    "rows": schema["total_rows"],
                    "columns": schema["total_columns"],
                    "size_mb": schema["size_mb"],
                    "inspect_wall_ms": round(schema_ms, 3),
                    "schema_bytes": len(schema_payload),
                    "schema_token_estimate": max(1, len(schema_payload) // 4),
                    "schema": schema,
                    "profile_column": column,
                    "profile_wall_ms": round(profile_ms, 3),
                    "profile_bytes": len(profile_payload),
                    "profile_token_estimate": max(1, len(profile_payload) // 4),
                    "profile": profile,
                }
            )
    finally:
        engine.close()
    return records


def _run_failure_probes(data_dir: str, work_dir: str, memory_limit: str, threads: int) -> List[Dict[str, Any]]:
    engine = DuckDBAdapter(
        memory_limit=memory_limit,
        temp_directory=os.path.join(work_dir, "probe_tmp"),
        threads=threads,
    )
    dispatcher = ToolDispatcher(
        [
            SchemaInspectorTool(engine),
            OutOfCoreSQLTool(engine),
            ProfileSketcherTool(engine),
        ]
    )
    orders = os.path.join(data_dir, "orders.csv").replace("'", "''")
    probes: List[Dict[str, Any]] = []
    try:
        missing = os.path.join(work_dir, "missing_orders.csv")
        missing_result = dispatcher.dispatch("inspect_dataset_schema", {"file_path": missing})
        probes.append(
            {
                "probe": "missing_dataset_path",
                "error_present": "error" in missing_result,
                "error_class": missing_result.get("error_class"),
                "recovery_hint_present": bool(missing_result.get("recovery_hint")),
                "error": missing_result.get("error"),
            }
        )
        wrong_query = f"SELECT missing_column FROM read_csv_auto('{orders}', header=true)"
        wrong_result = dispatcher.dispatch(
            "execute_out_of_core_sql",
            {
                "query": wrong_query,
                "output_path": os.path.join(work_dir, "probe_wrong.parquet"),
            },
        )
        probes.append(
            {
                "probe": "wrong_column_query",
                "error_present": "error" in wrong_result,
                "error_class": wrong_result.get("error_class"),
                "recovery_hint_present": bool(wrong_result.get("recovery_hint")),
                "error": wrong_result.get("error"),
            }
        )
        corrected_query = (
            f"SELECT COUNT(*) AS row_count FROM read_csv_auto('{orders}', header=true)"
        )
        corrected_output = os.path.join(work_dir, "probe_corrected.parquet")
        corrected_result = dispatcher.dispatch(
            "execute_out_of_core_sql",
            {"query": corrected_query, "output_path": corrected_output},
        )
        probes.append(
            {
                "probe": "corrected_query_after_schema_error",
                "status": corrected_result.get("status"),
                "rows_written": corrected_result.get("rows_written"),
                "output_exists": os.path.exists(corrected_output),
                "error": corrected_result.get("error"),
            }
        )
    finally:
        engine.close()
    return probes


def run_study(
    output_path: str,
    expected_output_path: str,
    work_root: Optional[str] = None,
    memory_limit: str = "256MB",
    memory_limits: Optional[List[str]] = None,
    process_cap_mb: int = 4096,
    timeout_sec: float = 300.0,
    threads: int = 2,
    seed: int = DEFAULT_SEED,
    customers_rows: int = DEFAULT_CUSTOMERS,
    orders_rows: int = DEFAULT_ORDERS,
    items_per_order: int = DEFAULT_ITEMS_PER_ORDER,
) -> Dict[str, Any]:
    conditions = memory_limits or [memory_limit]
    primary_memory_limit = conditions[0]
    started_at = time.time()
    temp_context = None
    if work_root is None:
        temp_context = tempfile.TemporaryDirectory(prefix="hexanna_portability_")
        work_root = temp_context.name
    os.makedirs(work_root, exist_ok=True)
    try:
        dataset_dir = os.path.join(work_root, "dataset")
        dataset_info = generate_mixed_dataset(
            dataset_dir,
            seed=seed,
            customers=customers_rows,
            orders=orders_rows,
            items_per_order=items_per_order,
        )
        expected = compute_expected_outputs(dataset_info, dataset_dir)
        write_expected_outputs(expected, expected_output_path)

        metadata_inspections = _measure_metadata(
            dataset_dir, primary_memory_limit, work_root, threads
        )
        queries = build_queries(dataset_dir)
        workload_results: List[Dict[str, Any]] = []
        for condition in conditions:
            condition_tag = condition.lower().replace(" ", "")
            for workload_id in WORKLOAD_IDS:
                output_file = os.path.join(
                    work_root, "outputs", condition_tag, f"{workload_id}.parquet"
                )
                measured = _run_isolated_workload(
                    workload_id,
                    dataset_dir,
                    output_file,
                    os.path.join(work_root, "tmp", condition_tag, workload_id),
                    condition,
                    process_cap_mb,
                    timeout_sec,
                    threads,
                )
                actual_rows: List[Dict[str, Any]] = []
                if measured["output_exists"]:
                    try:
                        actual_rows = pq.read_table(output_file).to_pylist()
                    except Exception:
                        actual_rows = []
                normalized = normalize_rows(workload_id, actual_rows)
                actual_digest = rows_digest(normalized)
                expected_entry = expected["workloads"][workload_id]
                verification = {
                    "expected_row_count": expected_entry["row_count"],
                    "actual_row_count": len(normalized),
                    "expected_digest": expected_entry["digest"],
                    "actual_digest": actual_digest,
                    "row_count_match": len(normalized) == expected_entry["row_count"],
                    "digest_match": actual_digest == expected_entry["digest"],
                }
                verified = bool(
                    measured["status"] == "success"
                    and measured["output_exists"]
                    and verification["row_count_match"]
                    and verification["digest_match"]
                )
                workload_results.append(
                    {
                        "workload_id": workload_id,
                        "description": WORKLOAD_DESCRIPTIONS[workload_id],
                        "memory_limit": condition,
                        "query": queries[workload_id],
                        **measured,
                        "verification": verification,
                        "verified": verified,
                    }
                )

        failure_probes = _run_failure_probes(
            dataset_dir, work_root, primary_memory_limit, threads
        )
        hardware = collect_hardware_manifest()
        results: Dict[str, Any] = {
            "metadata": {
                "timestamp": started_at,
                "git_commit": hardware.get("git_commit"),
                "hardware": hardware,
                "cgroup_limits": _read_cgroup_limits(),
                "protocol": (
                    "Deterministic mixed CSV/Parquet dataset generated from a fixed seed. Each workload "
                    "executes in a fresh child process through the real HexannaRuntime and typed DuckDB "
                    "tools driven by a deterministic replay gateway. Output artifacts are verified "
                    "against an independent Python oracle stored in portability_expected_outputs.json. "
                    "No live model endpoint is called."
                ),
                "dataset": dataset_manifest(dataset_info),
                "memory_limit": primary_memory_limit,
                "memory_limits": conditions,
                "threads": threads,
                "process_cap_mb": process_cap_mb,
                "expected_outputs_file": os.path.basename(expected_output_path),
                "expected_outputs_sha256": __import__("hashlib").sha256(
                    open(expected_output_path, "rb").read()
                ).hexdigest(),
                "workloads": list(WORKLOAD_IDS),
                "live_model_endpoints": {
                    "status": "not_measured",
                    "reason": "Portability study measures local execution with a deterministic replay gateway.",
                },
            },
            "metadata_inspections": metadata_inspections,
            "workloads": workload_results,
            "failure_probes": failure_probes,
        }
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        temp_path = output_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump(results, handle, indent=2)
            handle.write("\n")
        os.replace(temp_path, output_path)
        return results
    finally:
        if temp_context is not None:
            temp_context.cleanup()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Tier 3 mixed-format portability study.")
    parser.add_argument(
        "--output",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "portability_benchmarks.json"),
    )
    parser.add_argument(
        "--expected-output",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "portability_expected_outputs.json"),
    )
    parser.add_argument("--work-root", default=None)
    parser.add_argument("--memory-limit", default="256MB")
    parser.add_argument(
        "--memory-limits",
        default=None,
        help="Comma-separated DuckDB memory limits; overrides --memory-limit when set.",
    )
    parser.add_argument("--process-cap-mb", type=int, default=4096)
    parser.add_argument("--timeout-sec", type=float, default=300.0)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--customers-rows", type=int, default=DEFAULT_CUSTOMERS)
    parser.add_argument("--orders-rows", type=int, default=DEFAULT_ORDERS)
    parser.add_argument("--items-per-order", type=int, default=DEFAULT_ITEMS_PER_ORDER)
    args = parser.parse_args()
    memory_limits = (
        [item.strip() for item in args.memory_limits.split(",") if item.strip()]
        if args.memory_limits
        else None
    )
    results = run_study(
        args.output,
        args.expected_output,
        work_root=args.work_root,
        memory_limit=args.memory_limit,
        memory_limits=memory_limits,
        process_cap_mb=args.process_cap_mb,
        timeout_sec=args.timeout_sec,
        threads=args.threads,
        seed=args.seed,
        customers_rows=args.customers_rows,
        orders_rows=args.orders_rows,
        items_per_order=args.items_per_order,
    )
    print(f"[*] Wrote portability results to {args.output}")
    for item in results["workloads"]:
        print(
            f"[*] {item['memory_limit']} {item['workload_id']}: status={item['status']} "
            f"rss={item['peak_rss_mb']}MB wall={item['wall_clock_sec']}s "
            f"spill={item['disk_spill_mb']}MB verified={item['verified']}"
        )
    print(f"[*] Expected outputs written to {args.expected_output}")


if __name__ == "__main__":
    main()
