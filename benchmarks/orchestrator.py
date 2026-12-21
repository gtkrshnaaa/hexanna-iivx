import os
import sys
import json
import math
import time
import argparse
import platform
import statistics
import subprocess
from collections import Counter
from typing import Any, Dict, List, Optional

import psutil

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from benchmarks.datasets.generate_workloads import generate_tpch_dataset
from benchmarks.profiling.process_runner import run_measured_worker

SYSTEM_DISPLAY = {
    "hexanna": "Hexanna IIVX",
    "raw_duckdb": "Raw DuckDB (Zero-LLM)",
    "polars": "Polars Streaming",
    "pandas": "Pandas (In-Memory)",
}

PROFILES = [
    ("a", "Profile-A (Scan/Agg)"),
    ("b", "Profile-B (Multi-Join)"),
    ("c", "Profile-C (Subquery/Window)"),
]

T_CRITICAL_95 = {
    2: 12.706,
    3: 4.303,
    4: 3.182,
    5: 2.776,
    6: 2.571,
    7: 2.447,
    8: 2.365,
    9: 2.306,
    10: 2.262,
}


def summarize_values(values: List[float]) -> Optional[Dict[str, Any]]:
    if not values:
        return None
    mean_value = statistics.mean(values)
    summary: Dict[str, Any] = {
        "mean": round(mean_value, 4),
        "std": None,
        "ci95": None,
        "n": len(values),
    }
    if len(values) >= 2:
        std_value = statistics.stdev(values)
        t_value = T_CRITICAL_95.get(len(values), 1.96)
        ci95 = t_value * std_value / math.sqrt(len(values))
        summary["std"] = round(std_value, 4)
        summary["ci95"] = round(ci95, 4)
    return summary


def aggregate_experiments(experiments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    groups: Dict[Any, List[Dict[str, Any]]] = {}
    for record in experiments:
        key = (
            float(record["scale_factor"]),
            record["profile_key"],
            record["system_key"],
        )
        groups.setdefault(key, []).append(record)
    aggregates: List[Dict[str, Any]] = []
    for key in sorted(groups.keys(), key=lambda item: (item[0], item[1], item[2])):
        records = groups[key]
        successful = [record for record in records if record.get("status") == "success"]
        statuses = Counter(record.get("status", "unknown") for record in records)
        spill_values = [float(record.get("disk_spill_mb") or 0.0) for record in records]
        spill_summary = summarize_values(spill_values) or {"mean": 0.0, "std": None, "ci95": None, "n": 0}
        spill_summary["max"] = round(max(spill_values), 4) if spill_values else 0.0
        first = records[0]
        aggregates.append(
            {
                "scale_factor": first["scale_factor"],
                "scale_label": first["scale_label"],
                "profile": first["profile"],
                "profile_key": first["profile_key"],
                "system": first["system"],
                "system_key": first["system_key"],
                "runs": len(records),
                "successes": len(successful),
                "failures": len(records) - len(successful),
                "statuses": dict(statuses),
                "peak_rss_mb": summarize_values(
                    [float(record["peak_rss_mb"]) for record in records]
                ),
                "wall_clock_sec": summarize_values(
                    [float(record["wall_clock_sec"]) for record in successful]
                ),
                "disk_spill_mb": spill_summary,
                "prompt_tokens": summarize_values(
                    [float(record.get("prompt_tokens") or 0) for record in successful]
                ),
                "completion_tokens": summarize_values(
                    [float(record.get("completion_tokens") or 0) for record in successful]
                ),
            }
        )
    return aggregates


def parse_scales(raw: str) -> List[float]:
    scales = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        scales.append(float(part))
    if not scales:
        raise ValueError("At least one scale factor is required")
    return scales


def scale_tag(scale: float) -> str:
    return f"sf{scale:g}"


def scale_label(scale: float) -> str:
    return f"SF-{scale:g} ({scale:g} GB)"


def _read_git_commit_without_git() -> Optional[str]:
    git_dir = os.path.join(REPO_ROOT, ".git")
    head_path = os.path.join(git_dir, "HEAD")
    try:
        with open(head_path, "r", encoding="utf-8") as handle:
            head = handle.read().strip()
    except OSError:
        return None
    if not head.startswith("ref:"):
        return head or None
    ref = head.split(":", 1)[1].strip()
    ref_path = os.path.join(git_dir, ref)
    try:
        with open(ref_path, "r", encoding="utf-8") as handle:
            return handle.read().strip() or None
    except OSError:
        pass
    packed_path = os.path.join(git_dir, "packed-refs")
    try:
        with open(packed_path, "r", encoding="utf-8") as handle:
            for line in handle:
                parts = line.strip().split(" ", 1)
                if len(parts) == 2 and parts[1] == ref:
                    return parts[0]
    except OSError:
        return None
    return None


def collect_hardware_manifest() -> Dict[str, Any]:
    cpu_model = platform.processor() or "unknown"
    try:
        with open("/proc/cpuinfo", "r", encoding="utf-8") as handle:
            for line in handle:
                if line.lower().startswith("model name"):
                    cpu_model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass

    git_commit = None
    try:
        git_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        git_commit = _read_git_commit_without_git()

    return {
        "cpu_model": cpu_model,
        "cpu_cores_physical": psutil.cpu_count(logical=False),
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "total_ram_mb": round(psutil.virtual_memory().total / (1024 * 1024), 2),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "git_commit": git_commit,
    }


def describe_dataset(dataset_dir: str, scale_factor: float) -> Dict[str, Any]:
    import duckdb

    lineitem_path = os.path.join(dataset_dir, "lineitem.parquet")
    conn = duckdb.connect(database=":memory:")
    try:
        conn.execute("SET threads = 4;")
        row_count = conn.execute(
            f"SELECT COUNT(*) FROM read_parquet('{lineitem_path}')"
        ).fetchone()[0]
    finally:
        conn.close()

    total_bytes = 0
    for filename in os.listdir(dataset_dir):
        file_path = os.path.join(dataset_dir, filename)
        if os.path.isfile(file_path):
            total_bytes += os.path.getsize(file_path)

    return {
        "scale_factor": scale_factor,
        "scale_label": scale_label(scale_factor),
        "data_dir": dataset_dir,
        "lineitem_rows": int(row_count),
        "total_parquet_mb": round(total_bytes / (1024 * 1024), 4),
        "total_parquet_bytes": int(total_bytes),
    }


def run_benchmark_suite(
    data_dir: str,
    output_json: str,
    scales: List[float],
    systems: List[str],
    memory_limit: str = "2GB",
    memory_cap_mb: int = 4096,
    timeout_sec: float = 900.0,
    repetitions: int = 1,
) -> Dict[str, Any]:
    if repetitions < 1:
        raise ValueError("repetitions must be at least 1")
    os.makedirs(os.path.dirname(os.path.abspath(output_json)), exist_ok=True)

    results: Dict[str, Any] = {
        "metadata": {
            "timestamp": time.time(),
            "data_dir": data_dir,
            "profiles": [label for _key, label in PROFILES],
            "systems": [SYSTEM_DISPLAY[key] for key in systems],
            "scales": scales,
            "memory_limit": memory_limit,
            "process_memory_cap_mb": memory_cap_mb,
            "worker_timeout_sec": timeout_sec,
            "repetitions": repetitions,
            "hardware": collect_hardware_manifest(),
            "protocol": (
                "Each system/profile/scale/repetition cell runs in an isolated child process. "
                "Peak RSS is sampled from the child process tree at 10 ms intervals. "
                "Cells exceeding process_memory_cap_mb are killed and reported as OOM_KILLED. "
                "Disk spill is the peak size of the per-cell DuckDB temp directory. "
                "Aggregates report mean, sample standard deviation, and 95% t-based confidence interval across repetitions."
            ),
        },
        "datasets": [],
        "experiments": [],
        "aggregates": [],
        "ablation": {
            "status": "not_measured",
            "reason": (
                "Ablation accuracy metrics require a live LLM fault-injection evaluation; "
                "offline simulated gateways cannot produce valid first-shot accuracy figures."
            ),
        },
        "error_taxonomy": {
            "status": "not_measured",
            "reason": (
                "Error recovery taxonomy requires the live fault-injection harness tracked "
                "in the Tier 2 reliability evaluation."
            ),
        },
    }

    for scale in scales:
        tag = scale_tag(scale)
        dataset_dir = os.path.join(data_dir, tag)
        if not os.path.exists(os.path.join(dataset_dir, "lineitem.parquet")):
            print(f"[*] Generating TPC-H dataset at scale {scale:g} in {dataset_dir}...")
            generate_tpch_dataset(dataset_dir, scale)
        dataset_info = describe_dataset(dataset_dir, scale)
        results["datasets"].append(dataset_info)

        for repetition in range(1, repetitions + 1):
            for profile_key, profile_label in PROFILES:
                for system_key in systems:
                    system_label = SYSTEM_DISPLAY[system_key]
                    output_path = os.path.join(
                        data_dir,
                        "results",
                        tag,
                        f"{profile_key}_{system_key}_rep{repetition}.parquet",
                    )
                    temp_dir = os.path.join(
                        data_dir,
                        "tmp",
                        f"{tag}_{profile_key}_{system_key}_rep{repetition}",
                    )
                    measured = run_measured_worker(
                        system=system_key,
                        profile=profile_key,
                        data_dir=dataset_dir,
                        output_path=output_path,
                        temp_dir=temp_dir,
                        memory_limit=memory_limit,
                        memory_cap_mb=memory_cap_mb,
                        timeout_sec=timeout_sec,
                    )

                    record: Dict[str, Any] = {
                        "scale_factor": scale,
                        "scale_label": scale_label(scale),
                        "rows": dataset_info["lineitem_rows"],
                        "system": system_label,
                        "system_key": system_key,
                        "profile": profile_label,
                        "profile_key": profile_key,
                        "repetition": repetition,
                        "peak_rss_mb": measured.peak_rss_mb,
                        "wall_clock_sec": measured.wall_clock_sec,
                        "prompt_tokens": measured.prompt_tokens,
                        "completion_tokens": measured.completion_tokens,
                        "disk_spill_mb": measured.disk_spill_mb,
                        "status": measured.status,
                    }
                    if measured.output_rows is not None:
                        record["output_rows"] = measured.output_rows
                    if measured.iterations is not None:
                        record["iterations"] = measured.iterations
                    if measured.error:
                        record["error"] = measured.error

                    results["experiments"].append(record)
                    print(
                        f"[measured] rep={repetition}/{repetitions} | {scale_label(scale)} | "
                        f"{system_label:24s} | {profile_label:28s} | "
                        f"status={measured.status} | rss={measured.peak_rss_mb:.1f} MB | "
                        f"wall={measured.wall_clock_sec:.2f} s | spill={measured.disk_spill_mb:.1f} MB"
                    )

    results["aggregates"] = aggregate_experiments(results["experiments"])

    tmp_root = os.path.join(data_dir, "tmp")
    if os.path.isdir(tmp_root) and not os.listdir(tmp_root):
        os.rmdir(tmp_root)

    results_path = output_json
    temp_output = results_path + ".tmp"
    with open(temp_output, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
        handle.write("\n")
    os.replace(temp_output, results_path)

    print(f"[*] Measured benchmark results exported to: {output_json}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run measured out-of-core benchmark matrix.")
    parser.add_argument("--data-dir", default=os.path.join(REPO_ROOT, "benchmarks", "data"))
    parser.add_argument(
        "--output",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "comprehensive_benchmarks.json"),
    )
    parser.add_argument(
        "--scales",
        default="1",
        help="Comma-separated TPC-H scale factors (for example: 1,5,10).",
    )
    parser.add_argument(
        "--systems",
        default="hexanna,raw_duckdb,polars,pandas",
        help="Comma-separated system keys.",
    )
    parser.add_argument("--memory-limit", default="2GB")
    parser.add_argument("--memory-cap-mb", type=int, default=4096)
    parser.add_argument("--timeout-sec", type=float, default=900.0)
    parser.add_argument("--repetitions", type=int, default=1)
    args = parser.parse_args()

    systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    for system in systems:
        if system not in SYSTEM_DISPLAY:
            parser.error(f"Unknown system '{system}'. Valid: {', '.join(SYSTEM_DISPLAY)}")

    run_benchmark_suite(
        data_dir=args.data_dir,
        output_json=args.output,
        scales=parse_scales(args.scales),
        systems=systems,
        memory_limit=args.memory_limit,
        memory_cap_mb=args.memory_cap_mb,
        timeout_sec=args.timeout_sec,
        repetitions=args.repetitions,
    )


if __name__ == "__main__":
    main()
