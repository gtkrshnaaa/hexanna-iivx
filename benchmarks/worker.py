import os
import sys
import json
import argparse
from typing import Any, Dict

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

SYSTEM_METHODS = {
    "hexanna": "hexanna",
    "raw_duckdb": "raw_duckdb",
    "polars": "polars",
    "pandas": "pandas",
}

PROFILE_METHODS = {
    "a": "run_profile_a_scan_agg",
    "b": "run_profile_b_multiway_join",
    "c": "run_profile_c_subquery_window",
}


def _classify_failure(exc: BaseException) -> str:
    message = str(exc).lower()
    if isinstance(exc, MemoryError) or "out of memory" in message or "oom" in message:
        return "OOM_KILLED"
    return "failed"


def execute_workload(
    system: str,
    profile: str,
    data_dir: str,
    output_path: str,
    memory_limit: str,
    enable_sketcher: bool,
) -> Dict[str, Any]:
    if system not in SYSTEM_METHODS:
        raise ValueError(f"Unknown system: {system}")
    if profile not in PROFILE_METHODS:
        raise ValueError(f"Unknown profile: {profile}")

    method_name = PROFILE_METHODS[profile]
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    if os.path.exists(output_path):
        os.remove(output_path)

    if system == "hexanna":
        from benchmarks.baselines.hexanna_runner import HexannaBenchmarkRunner

        runner = HexannaBenchmarkRunner(
            data_dir,
            memory_limit=memory_limit,
            enable_profile_sketcher=enable_sketcher,
        )
        try:
            result = getattr(runner, method_name)(output_path)
        finally:
            runner.close()
    elif system == "raw_duckdb":
        from benchmarks.baselines.raw_duckdb_runner import RawDuckDBBaseline

        runner = RawDuckDBBaseline(data_dir, memory_limit=memory_limit)
        try:
            result = getattr(runner, method_name)(output_path)
        finally:
            runner.close()
    elif system == "polars":
        from benchmarks.baselines.polars_runner import PolarsStreamingBaseline

        runner = PolarsStreamingBaseline(data_dir)
        result = getattr(runner, method_name)(output_path)
    else:
        from benchmarks.baselines.pandas_ai_runner import NaivePandasBaseline

        runner = NaivePandasBaseline(data_dir)
        result = getattr(runner, method_name)(output_path)

    output_info: Dict[str, Any] = {
        "output_exists": os.path.exists(output_path),
        "output_size_bytes": os.path.getsize(output_path) if os.path.exists(output_path) else 0,
    }
    return {
        "status": "success",
        "worker_result": result,
        "output": output_info,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute one isolated benchmark workload cell.")
    parser.add_argument("--system", required=True, choices=sorted(SYSTEM_METHODS))
    parser.add_argument("--profile", required=True, choices=sorted(PROFILE_METHODS))
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--memory-limit", default="2GB")
    parser.add_argument("--no-sketcher", action="store_true")
    args = parser.parse_args()

    payload: Dict[str, Any]
    try:
        payload = execute_workload(
            system=args.system,
            profile=args.profile,
            data_dir=args.data_dir,
            output_path=args.output,
            memory_limit=args.memory_limit,
            enable_sketcher=not args.no_sketcher,
        )
    except BaseException as exc:  # noqa: BLE001 - status is serialized for the parent monitor
        payload = {
            "status": _classify_failure(exc),
            "error": f"{type(exc).__name__}: {exc}",
        }

    print(json.dumps(payload), flush=True)
    sys.exit(0)


if __name__ == "__main__":
    main()
