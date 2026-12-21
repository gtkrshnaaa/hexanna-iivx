"""Run the Tier 2 live-model fault-injection reliability study."""

import argparse
import json
import os
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.adapters.llm.gateway_factory import create_gateway
from hexanna.domain.exceptions import InfiniteLoopDetectedException
from hexanna.domain.policies import ResourcePolicy
from hexanna.harness.runtime import HexannaRuntime
from hexanna.tools.out_of_core_sql import OutOfCoreSQLTool
from hexanna.tools.profile_sketcher import ProfileSketcherTool
from hexanna.tools.schema_inspector import SchemaInspectorTool
from benchmarks.orchestrator import collect_hardware_manifest
from benchmarks.reliability.corpus import FAULT_CLASSES, write_orders_dataset
from benchmarks.reliability.fault_injected_gateway import FaultInjectedGateway
from benchmarks.reliability.live_corpus import (
    LIVE_MODELS,
    build_live_episodes,
    compute_expected_status_aggregates,
    select_models,
    verify_status_output,
)
from benchmarks.reliability.run_reliability_study import StrictResultSQLTool


def _check_credentials(models: List[Dict[str, Any]]) -> None:
    missing = []
    for model in models:
        if not os.getenv(model["api_key_env"]):
            missing.append(model["api_key_env"])
        if not os.getenv(model["base_url_env"]):
            missing.append(model["base_url_env"])
    if missing:
        raise RuntimeError(
            "Missing live model environment variables: " + ", ".join(sorted(set(missing)))
        )


def _objective(dataset_path: str, output_path: str) -> str:
    return (
        f"Complete this local data engineering task using the CSV dataset at '{dataset_path}'. "
        "Compute one row per status with columns status, order_count, and total_amount "
        "(the sum of amount rounded to two decimals), ordered by status, and write the result "
        f"to '{output_path}' using execute_out_of_core_sql. Use inspect_dataset_schema or "
        "profile_column_sketches if helpful. If a query fails, inspect the error message and "
        "recover with a corrected query before finishing."
    )


def _preflight(models: List[Dict[str, Any]]) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for model in models:
        started = time.perf_counter()
        gateway = create_gateway(model_name=model["model_name"])
        response = gateway.call_with_tools(
            [{"role": "user", "content": "Reply strictly with the single word READY."}],
            [],
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
        content = (response.get("content") or "").strip()
        results[model["key"]] = {
            "model_name": model["model_name"],
            "status": "ok" if content else "empty_response",
            "response_preview": content[:80],
            "wall_clock_ms": elapsed_ms,
        }
    return results


def run_live_episode(
    episode: Dict[str, Any],
    model_spec: Dict[str, Any],
    expected_aggregates: Dict[str, Dict[str, Any]],
    work_dir: str,
    memory_limit: str = "256MB",
    policy: Optional[ResourcePolicy] = None,
) -> Dict[str, Any]:
    output_path = os.path.join(
        work_dir,
        f"live_{model_spec['key']}_{episode['fault_class']}_{episode['scenario']}.parquet",
    )
    if os.path.exists(output_path):
        os.remove(output_path)
    engine = DuckDBAdapter(
        memory_limit=memory_limit,
        temp_directory=os.path.join(work_dir, "duckdb_tmp"),
    )
    inner_gateway = create_gateway(
        model_name=model_spec["model_name"],
        session_id=(
            f"hexanna-live-{model_spec['key']}-"
            f"{episode['fault_class']}-{episode['scenario']}"
        ),
    )
    gateway = FaultInjectedGateway(inner_gateway, episode["fault_sql"], output_path)
    runtime = HexannaRuntime(
        llm_gateway=gateway,
        tools=[
            SchemaInspectorTool(engine),
            StrictResultSQLTool(engine),
            ProfileSketcherTool(engine),
        ],
        policy=policy,
    )
    started = time.perf_counter()
    tripped = False
    trip_message = None
    gateway_error = None
    history: List[Dict[str, Any]] = []
    iterations = 0
    api_calls = 0
    state_completed = False
    try:
        state = runtime.run(
            _objective(episode["dataset_path"], output_path),
            max_iterations=10,
            session_id=f"live-{model_spec['key']}-{episode['fault_class']}-{episode['scenario']}",
        )
        history = state.history
        iterations = state.iteration
        api_calls = state.api_calls
        state_completed = state.completed
    except InfiniteLoopDetectedException as err:
        tripped = True
        trip_message = str(err)
        api_calls = gateway.call_count
    except Exception as err:  # noqa: BLE001 - serialized as measured gateway failure
        gateway_error = f"{type(err).__name__}: {err}"
        api_calls = gateway.call_count
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
    engine.close()

    errors = [
        step["output"].get("error_class", "unknown")
        for step in history
        if isinstance(step.get("output"), dict) and "error" in step["output"]
    ]
    success_step = None
    for step in history:
        output = step.get("output")
        if (
            isinstance(output, dict)
            and output.get("status") == "success"
            and output.get("rows_written", 0) > 0
        ):
            success_step = step
    recovered = bool(
        not tripped
        and gateway_error is None
        and success_step is not None
        and os.path.exists(output_path)
        and os.path.getsize(output_path) > 0
    )
    retries = history.index(success_step) if recovered and success_step is not None else None
    semantic = verify_status_output(output_path, expected_aggregates)
    estimated_cost = (
        gateway.prompt_tokens * model_spec["input_price_per_million"]
        + gateway.completion_tokens * model_spec["output_price_per_million"]
    ) / 1_000_000.0
    return {
        "model_key": model_spec["key"],
        "model_label": model_spec["label"],
        "model_name": model_spec["model_name"],
        "protocol": model_spec["protocol"],
        "open_weights": model_spec["open_weights"],
        "fault_class": episode["fault_class"],
        "scenario": episode["scenario"],
        "fault_detected": bool(errors and errors[0] == episode["fault_class"]),
        "errors_observed": errors,
        "recovered": recovered,
        "semantic_verified": semantic["semantic_verified"],
        "semantic_detail": semantic,
        "recovery_retries": retries,
        "attempts": len(history),
        "iterations": iterations,
        "api_calls": api_calls,
        "forced_calls": gateway.forced_calls,
        "live_calls": gateway.live_calls,
        "prompt_tokens": gateway.prompt_tokens,
        "completion_tokens": gateway.completion_tokens,
        "total_tokens": gateway.total_tokens,
        "estimated_cost_usd": round(estimated_cost, 6),
        "circuit_breaker_tripped": tripped,
        "trip_message": trip_message,
        "gateway_error": gateway_error or (gateway.gateway_errors[0] if gateway.gateway_errors else None),
        "completed": state_completed,
        "output_rows": success_step["output"].get("rows_written") if success_step else 0,
        "wall_clock_ms": elapsed_ms,
    }


def summarize_live_taxonomy(episodes: List[Dict[str, Any]], models: List[Dict[str, Any]]):
    rows: List[Dict[str, Any]] = []
    for model in models:
        for fault_class in FAULT_CLASSES:
            group = [
                ep
                for ep in episodes
                if ep["model_key"] == model["key"] and ep["fault_class"] == fault_class
            ]
            recovered = [ep for ep in group if ep["recovered"]]
            semantic = [ep for ep in group if ep["semantic_verified"]]
            retry_values = [
                ep["recovery_retries"]
                for ep in recovered
                if ep["recovery_retries"] is not None
            ]
            distribution: Dict[str, int] = {}
            for ep in group:
                key = "unrecovered" if not ep["recovered"] else str(ep["recovery_retries"])
                distribution[key] = distribution.get(key, 0) + 1
            rows.append(
                {
                    "model_key": model["key"],
                    "model": model["label"],
                    "model_name": model["model_name"],
                    "fault_class": fault_class,
                    "episodes": len(group),
                    "fault_detected": sum(1 for ep in group if ep["fault_detected"]),
                    "recovered": len(recovered),
                    "recovery_rate": round(len(recovered) / len(group), 4) if group else 0.0,
                    "semantic_verified": len(semantic),
                    "semantic_rate": round(len(semantic) / len(group), 4) if group else 0.0,
                    "mean_retries_recovered": round(sum(retry_values) / len(retry_values), 3)
                    if retry_values
                    else None,
                    "mean_live_calls": round(
                        sum(ep["live_calls"] for ep in group) / len(group), 3
                    )
                    if group
                    else None,
                    "mean_prompt_tokens": round(
                        sum(ep["prompt_tokens"] for ep in group) / len(group), 2
                    )
                    if group
                    else None,
                    "mean_completion_tokens": round(
                        sum(ep["completion_tokens"] for ep in group) / len(group), 2
                    )
                    if group
                    else None,
                    "total_estimated_cost_usd": round(
                        sum(ep["estimated_cost_usd"] for ep in group), 6
                    ),
                    "retry_distribution": distribution,
                    "mean_wall_clock_ms": round(
                        sum(ep["wall_clock_ms"] for ep in group) / len(group), 3
                    )
                    if group
                    else None,
                }
            )
    return rows


def summarize_live_overall(episodes: List[Dict[str, Any]], models: List[Dict[str, Any]]):
    rows: List[Dict[str, Any]] = []
    for model in models:
        group = [ep for ep in episodes if ep["model_key"] == model["key"]]
        recovered = [ep for ep in group if ep["recovered"]]
        semantic = [ep for ep in group if ep["semantic_verified"]]
        retry_values = [
            ep["recovery_retries"] for ep in recovered if ep["recovery_retries"] is not None
        ]
        rows.append(
            {
                "model_key": model["key"],
                "model": model["label"],
                "model_name": model["model_name"],
                "protocol": model["protocol"],
                "open_weights": model["open_weights"],
                "episodes": len(group),
                "fault_detected": sum(1 for ep in group if ep["fault_detected"]),
                "recovered": len(recovered),
                "recovery_rate": round(len(recovered) / len(group), 4) if group else 0.0,
                "semantic_verified": len(semantic),
                "semantic_rate": round(len(semantic) / len(group), 4) if group else 0.0,
                "mean_retries_recovered": round(sum(retry_values) / len(retry_values), 3)
                if retry_values
                else None,
                "mean_live_calls": round(
                    sum(ep["live_calls"] for ep in group) / len(group), 3
                )
                if group
                else None,
                "mean_iterations": round(
                    sum(ep["iterations"] for ep in group) / len(group), 3
                )
                if group
                else None,
                "circuit_breaker_trips": sum(1 for ep in group if ep["circuit_breaker_tripped"]),
                "gateway_errors": sum(1 for ep in group if ep["gateway_error"]),
                "prompt_tokens": sum(ep["prompt_tokens"] for ep in group),
                "completion_tokens": sum(ep["completion_tokens"] for ep in group),
                "total_tokens": sum(ep["total_tokens"] for ep in group),
                "total_estimated_cost_usd": round(
                    sum(ep["estimated_cost_usd"] for ep in group), 6
                ),
                "mean_episode_wall_clock_ms": round(
                    sum(ep["wall_clock_ms"] for ep in group) / len(group), 3
                )
                if group
                else None,
            }
        )
    return rows


def run_live_study(
    output_path: str,
    scenarios_per_class: int = 6,
    memory_limit: str = "256MB",
    work_root: Optional[str] = None,
    model_keys: Optional[List[str]] = None,
    preflight: bool = True,
) -> Dict[str, Any]:
    models = select_models(model_keys)
    _check_credentials(models)
    started_at = time.time()
    temp_context = None
    if work_root is None:
        temp_context = tempfile.TemporaryDirectory(prefix="hexanna_live_reliability_")
        work_root = temp_context.name
    os.makedirs(work_root, exist_ok=True)
    try:
        preflight_results = _preflight(models) if preflight else {}
        dataset = write_orders_dataset(os.path.join(work_root, "dataset"))
        expected = compute_expected_status_aggregates(dataset["path"])
        episodes_spec = build_live_episodes(
            dataset["path"], scenarios_per_class=scenarios_per_class, models=models
        )
        measured_episodes: List[Dict[str, Any]] = []
        for episode in episodes_spec:
            episode_with_path = dict(episode)
            episode_with_path["dataset_path"] = dataset["path"]
            model_spec = next(m for m in models if m["key"] == episode["model_key"])
            measured = run_live_episode(
                episode_with_path,
                model_spec,
                expected,
                work_root,
                memory_limit=memory_limit,
            )
            measured_episodes.append(measured)
            print(
                f"[live] {model_spec['label']:24s} | {episode['fault_class']:12s} | "
                f"scenario={episode['scenario']} | recovered={measured['recovered']} | "
                f"semantic={measured['semantic_verified']} | live_calls={measured['live_calls']} | "
                f"wall={measured['wall_clock_ms']:.0f} ms"
            )
        taxonomy = summarize_live_taxonomy(measured_episodes, models)
        overall = summarize_live_overall(measured_episodes, models)
        hardware = collect_hardware_manifest()
        results: Dict[str, Any] = {
            "metadata": {
                "timestamp": started_at,
                "git_commit": hardware.get("git_commit"),
                "hardware": hardware,
                "protocol": (
                    "Each live episode executes in the real HexannaRuntime with typed DuckDB "
                    "tools. The first tool call is a forced deterministic faulty query; "
                    "subsequent turns are generated by a live OpenCode Go model endpoint. "
                    "Zero-row outputs are surfaced as empty_result faults. Recovery requires "
                    "a non-empty output artifact; semantic_verified requires exact per-status "
                    "counts and total amount against an independent Python oracle."
                ),
                "dataset": {
                    "rows": dataset["rows"],
                    "columns": dataset["columns"],
                    "sha256": dataset["sha256"],
                    "expected_status_aggregates": expected,
                },
                "memory_limit": memory_limit,
                "scenarios_per_class": scenarios_per_class,
                "fault_classes": list(FAULT_CLASSES),
                "models": [
                    {
                        **model,
                        "pricing_source": "OpenCode Go model listing checked 2026-12-21",
                    }
                    for model in models
                ],
                "preflight": preflight_results,
                "live_model_endpoints": {
                    "status": "measured",
                    "models": [model["model_name"] for model in models],
                },
            },
            "taxonomy": taxonomy,
            "overall": overall,
            "episodes": measured_episodes,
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
    parser = argparse.ArgumentParser(description="Run Tier 2 live-model reliability study.")
    parser.add_argument(
        "--output",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "reliability_live_benchmarks.json"),
    )
    parser.add_argument("--scenarios-per-class", type=int, default=6)
    parser.add_argument("--memory-limit", default="256MB")
    parser.add_argument("--work-root", default=None)
    parser.add_argument("--models", default=None, help="Comma-separated model keys")
    args = parser.parse_args()
    model_keys = [item.strip() for item in args.models.split(",")] if args.models else None
    results = run_live_study(
        args.output,
        scenarios_per_class=args.scenarios_per_class,
        memory_limit=args.memory_limit,
        work_root=args.work_root,
        model_keys=model_keys,
    )
    print(f"[*] Wrote live reliability results to {args.output}")
    for row in results["overall"]:
        print(
            f"[*] {row['model']}: recovered {row['recovered']}/{row['episodes']} "
            f"({row['recovery_rate'] * 100:.1f}%), semantic {row['semantic_verified']}/{row['episodes']}, "
            f"tokens={row['total_tokens']}, cost=${row['total_estimated_cost_usd']:.4f}"
        )


if __name__ == "__main__":
    main()
