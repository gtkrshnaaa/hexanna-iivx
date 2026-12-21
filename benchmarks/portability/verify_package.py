"""Verify a Tier 3 reproduction package against expected outputs."""

import argparse
import hashlib
import json
import os
import sys
from typing import Any, Dict, List

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_RESULTS = os.path.join(REPO_ROOT, "benchmarks", "results", "portability_benchmarks.json")
DEFAULT_EXPECTED = os.path.join(
    REPO_ROOT, "benchmarks", "results", "portability_expected_outputs.json"
)


def verify_package(results_path: str, expected_path: str) -> Dict[str, Any]:
    with open(results_path, "r", encoding="utf-8") as handle:
        results = json.load(handle)
    with open(expected_path, "r", encoding="utf-8") as handle:
        expected = json.load(handle)
    with open(expected_path, "rb") as handle:
        expected_sha = hashlib.sha256(handle.read()).hexdigest()

    failures: List[str] = []
    if results["metadata"]["expected_outputs_sha256"] != expected_sha:
        failures.append("expected outputs digest mismatch")
    if results["metadata"]["dataset"] != expected["dataset"]:
        failures.append("dataset manifest mismatch")
    expected_ids = list(expected["workloads"].keys())
    measured_by_workload: Dict[str, List[Dict[str, Any]]] = {}
    for item in results["workloads"]:
        measured_by_workload.setdefault(item.get("workload_id"), []).append(item)
    if sorted(measured_by_workload.keys()) != sorted(expected_ids):
        failures.append("workload identifier mismatch")
    for workload_id in expected_ids:
        entries = measured_by_workload.get(workload_id, [])
        if not entries:
            failures.append(f"{workload_id}: missing measurement")
            continue
        expected_entry = expected["workloads"][workload_id]
        for item in entries:
            condition = item.get("memory_limit", "default")
            if item.get("status") != "success":
                failures.append(f"{workload_id} [{condition}]: status {item.get('status')}")
            if item.get("verified") is not True:
                failures.append(f"{workload_id} [{condition}]: output not verified")
            verification = item.get("verification", {})
            if verification.get("actual_digest") != expected_entry["digest"]:
                failures.append(f"{workload_id} [{condition}]: digest mismatch")
            if verification.get("actual_row_count") != expected_entry["row_count"]:
                failures.append(f"{workload_id} [{condition}]: row count mismatch")
    return {
        "verified": not failures,
        "failures": failures,
        "workloads": len(expected_ids),
        "measurements": len(results["workloads"]),
        "memory_limits": results["metadata"].get("memory_limits")
        or [results["metadata"].get("memory_limit")],
        "expected_outputs_sha256": expected_sha,
        "container_memory_limit_mb": results["metadata"].get("cgroup_limits", {}).get(
            "memory_limit_mb"
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify Tier 3 reproduction package outputs.")
    parser.add_argument("--results", default=DEFAULT_RESULTS)
    parser.add_argument("--expected", default=DEFAULT_EXPECTED)
    args = parser.parse_args()
    report = verify_package(args.results, args.expected)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["verified"] else 1)


if __name__ == "__main__":
    main()
