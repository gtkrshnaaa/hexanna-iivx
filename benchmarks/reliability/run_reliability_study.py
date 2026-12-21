"""Execute the seeded Tier 2 fault-injection reliability study."""

import argparse
import json
import os
import sys
import tempfile
import time
from typing import Any, Dict, List

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(REPO_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.adapters.llm.replay_gateway import ReplayGateway
from hexanna.domain.exceptions import InfiniteLoopDetectedException
from hexanna.domain.policies import ResourcePolicy
from hexanna.harness.runtime import HexannaRuntime
from hexanna.tools.out_of_core_sql import OutOfCoreSQLTool
from hexanna.tools.profile_sketcher import ProfileSketcherTool
from hexanna.tools.schema_inspector import SchemaInspectorTool
from benchmarks.reliability.corpus import (
    FAULT_CLASSES,
    PROFILE_SPECS,
    build_episodes,
    write_orders_dataset,
)


class StrictResultSQLTool(OutOfCoreSQLTool):
    """Surfaces zero-row outputs as structured empty_result faults."""

    def execute(self, query: str, output_path: str) -> Dict[str, Any]:
        result = super().execute(query=query, output_path=output_path)
        if result.get("rows_written", 0) == 0:
            return {
                "error": "empty_result: query produced 0 rows",
                "success": False,
                "rows_written": 0,
                "error_class": "empty_result",
            }
        return result


def _episode_trace(episode: Dict[str, Any], output_path: str) -> ReplayGateway:
    turns: List[Dict[str, Any]] = [
        {
            "content": "Execute first attempt.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "name": "execute_out_of_core_sql",
                    "arguments": {"query": episode["fault_sql"], "output_path": output_path},
                }
            ],
        }
    ]
    if episode["plan"] == "one_retry":
        turns.append(
            {
                "content": "Apply recovery query.",
                "tool_calls": [
                    {
                        "id": "call_2",
                        "name": "execute_out_of_core_sql",
                        "arguments": {"query": episode["fix_sql"], "output_path": output_path},
                    }
                ],
            }
        )
    elif episode["plan"] == "two_retries":
        turns.append(
            {
                "content": "First recovery attempt remains faulty.",
                "tool_calls": [
                    {
                        "id": "call_2",
                        "name": "execute_out_of_core_sql",
                        "arguments": {"query": episode["retry_sql"], "output_path": output_path},
                    }
                ],
            }
        )
        turns.append(
            {
                "content": "Apply final recovery query.",
                "tool_calls": [
                    {
                        "id": "call_3",
                        "name": "execute_out_of_core_sql",
                        "arguments": {"query": episode["fix_sql"], "output_path": output_path},
                    }
                ],
            }
        )
    turns.append({"content": "Episode finished.", "tool_calls": []})
    return ReplayGateway(turns, model_profile=episode["profile_key"], objective="Fault episode")


def run_episode(
    episode: Dict[str, Any],
    work_dir: str,
    memory_limit: str = "256MB",
    policy: ResourcePolicy = None,
) -> Dict[str, Any]:
    output_path = os.path.join(
        work_dir,
        f"{episode['profile_key']}_{episode['fault_class']}_{episode['scenario']}.parquet",
    )
    if os.path.exists(output_path):
        os.remove(output_path)
    engine = DuckDBAdapter(memory_limit=memory_limit, temp_directory=os.path.join(work_dir, "duckdb_tmp"))
    gateway = _episode_trace(episode, output_path)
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
    try:
        state = runtime.run(
            f"Fault injection episode {episode['fault_class']} {episode['scenario']}",
            max_iterations=10,
            session_id=output_path,
        )
        history = state.history
        iterations = state.iteration
        api_calls = state.api_calls
    except InfiniteLoopDetectedException as err:
        tripped = True
        trip_message = str(err)
        history = []
        iterations = 0
        api_calls = gateway.turns_consumed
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
        if isinstance(output, dict) and output.get("status") == "success" and output.get("rows_written", 0) > 0:
            success_step = step
    recovered = bool(
        not tripped
        and success_step is not None
        and os.path.exists(output_path)
        and os.path.getsize(output_path) > 0
    )
    attempts = len(history)
    retries = None
    if recovered and success_step is not None:
        retries = history.index(success_step)
    return {
        "profile": episode["profile"],
        "profile_key": episode["profile_key"],
        "fault_class": episode["fault_class"],
        "scenario": episode["scenario"],
        "plan": episode["plan"],
        "fault_detected": bool(errors and errors[0] == episode["fault_class"]),
        "errors_observed": errors,
        "recovered": recovered,
        "recovery_retries": retries,
        "attempts": attempts,
        "iterations": iterations,
        "api_calls": api_calls,
        "circuit_breaker_tripped": tripped,
        "trip_message": trip_message,
        "output_rows": success_step["output"].get("rows_written") if success_step else 0,
        "wall_clock_ms": elapsed_ms,
    }


class RepeatingGateway:
    def __init__(self, tool_call: Dict[str, Any], profile: str = "breaker-test"):
        self.tool_call = tool_call
        self.profile = profile
        self.call_count = 0

    def call_with_tools(self, messages, tools_schema, temperature: float = 0.0):
        self.call_count += 1
        call = dict(self.tool_call)
        call["id"] = f"call_{self.call_count}"
        return {"role": "assistant", "content": f"Turn {self.call_count}", "tool_calls": [call]}


class UniqueSuccessGateway:
    def __init__(self, output_dir: str, profile: str = "api-cap-test"):
        self.output_dir = output_dir
        self.profile = profile
        self.call_count = 0

    def call_with_tools(self, messages, tools_schema, temperature: float = 0.0):
        self.call_count += 1
        output_path = os.path.join(self.output_dir, f"api_cap_{self.call_count}.parquet")
        return {
            "role": "assistant",
            "content": f"Distinct query {self.call_count}",
            "tool_calls": [
                {
                    "id": f"call_{self.call_count}",
                    "name": "execute_out_of_core_sql",
                    "arguments": {
                        "query": f"SELECT {self.call_count} AS value",
                        "output_path": output_path,
                    },
                }
            ],
        }


class UniqueSchemaErrorGateway:
    def __init__(self, work_dir: str, profile: str = "consecutive-error-test"):
        self.work_dir = work_dir
        self.profile = profile
        self.call_count = 0

    def call_with_tools(self, messages, tools_schema, temperature: float = 0.0):
        self.call_count += 1
        return {
            "role": "assistant",
            "content": f"Distinct failing query {self.call_count}",
            "tool_calls": [
                {
                    "id": f"call_{self.call_count}",
                    "name": "execute_out_of_core_sql",
                    "arguments": {
                        "query": f"SELECT * FROM missing_table_{self.call_count}",
                        "output_path": os.path.join(self.work_dir, f"err_{self.call_count}.parquet"),
                    },
                }
            ],
        }


def _run_breaker(
    name: str,
    gateway: Any,
    engine: DuckDBAdapter,
    policy: ResourcePolicy,
    expected_threshold: int,
    benchmark_path: str,
    work_dir: str,
) -> Dict[str, Any]:
    tools = [
        SchemaInspectorTool(engine),
        StrictResultSQLTool(engine),
        ProfileSketcherTool(engine),
    ]
    runtime = HexannaRuntime(llm_gateway=gateway, tools=tools, policy=policy)
    started = time.perf_counter()
    tripped = False
    exception_type = None
    message = None
    try:
        runtime.run("Circuit breaker probe", max_iterations=40, session_id=f"breaker-{name}")
    except InfiniteLoopDetectedException as err:
        tripped = True
        exception_type = type(err).__name__
        message = str(err)
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
    engine.close()
    return {
        "trigger": name,
        "tripped": tripped,
        "exception": exception_type,
        "message": message,
        "expected_threshold": expected_threshold,
        "api_calls_observed": gateway.call_count,
        "matches_expected_bound": tripped and gateway.call_count == expected_threshold,
        "wall_clock_ms": elapsed_ms,
    }


def run_circuit_breaker_matrix(dataset_path: str, work_dir: str) -> List[Dict[str, Any]]:
    policy = ResourcePolicy()
    results: List[Dict[str, Any]] = []

    cyclic_gateway = RepeatingGateway(
        {"name": "inspect_dataset_schema", "arguments": {"file_path": dataset_path}},
        profile="cyclic-test",
    )
    results.append(
        _run_breaker(
            "cyclic_identical_calls",
            cyclic_gateway,
            DuckDBAdapter(memory_limit="256MB", temp_directory=os.path.join(work_dir, "tmp_cyclic")),
            policy,
            policy.max_consecutive_identical_calls + 1,
            dataset_path,
            work_dir,
        )
    )

    consecutive_gateway = UniqueSchemaErrorGateway(work_dir, profile="consecutive-error-test")
    results.append(
        _run_breaker(
            "consecutive_errors",
            consecutive_gateway,
            DuckDBAdapter(memory_limit="256MB", temp_directory=os.path.join(work_dir, "tmp_errors")),
            policy,
            policy.max_consecutive_errors,
            dataset_path,
            work_dir,
        )
    )

    api_gateway = UniqueSuccessGateway(work_dir, profile="api-cap-test")
    results.append(
        _run_breaker(
            "api_call_cap",
            api_gateway,
            DuckDBAdapter(memory_limit="256MB", temp_directory=os.path.join(work_dir, "tmp_api")),
            policy,
            policy.max_api_calls,
            dataset_path,
            work_dir,
        )
    )
    return results


def run_control_runs(dataset_path: str, work_dir: str) -> Dict[str, Any]:
    source = f"read_csv_auto('{dataset_path.replace(chr(39), chr(39) * 2)}')"
    query = f"SELECT status, count(*) AS n FROM {source} GROUP BY status ORDER BY status"
    runs: List[Dict[str, Any]] = []
    for index in range(30):
        output_path = os.path.join(work_dir, f"control_{index}.parquet")
        engine = DuckDBAdapter(memory_limit="256MB", temp_directory=os.path.join(work_dir, "tmp_control"))
        direct_started = time.perf_counter()
        direct_result = StrictResultSQLTool(engine).execute(query=query, output_path=output_path)
        direct_ms = round((time.perf_counter() - direct_started) * 1000.0, 3)

        trace = ReplayGateway(
            [
                {
                    "content": "Run validated query.",
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "name": "execute_out_of_core_sql",
                            "arguments": {"query": query, "output_path": output_path},
                        }
                    ],
                },
                {"content": "Done.", "tool_calls": []},
            ],
            model_profile="control-replay",
            objective="Control success run",
        )
        runtime = HexannaRuntime(
            llm_gateway=trace,
            tools=[SchemaInspectorTool(engine), StrictResultSQLTool(engine), ProfileSketcherTool(engine)],
        )
        started = time.perf_counter()
        tripped = False
        try:
            state = runtime.run(f"Control run {index}", max_iterations=10, session_id=f"control-{index}")
        except InfiniteLoopDetectedException:
            tripped = True
            state = None
        runtime_ms = round((time.perf_counter() - started) * 1000.0, 3)
        engine.close()
        runs.append(
            {
                "run": index,
                "completed": bool(state and state.completed),
                "false_trip": tripped,
                "iterations": state.iteration if state else 0,
                "api_calls": state.api_calls if state else trace.turns_consumed,
                "rows_written": direct_result.get("rows_written", 0),
                "direct_ms": direct_ms,
                "runtime_ms": runtime_ms,
                "overhead_ms": round(runtime_ms - direct_ms, 3),
            }
        )
    return {
        "runs": runs,
        "summary": {
            "runs": len(runs),
            "successful": sum(1 for run in runs if run["completed"]),
            "false_trips": sum(1 for run in runs if run["false_trip"]),
            "mean_direct_ms": round(sum(run["direct_ms"] for run in runs) / len(runs), 3),
            "mean_runtime_ms": round(sum(run["runtime_ms"] for run in runs) / len(runs), 3),
            "mean_overhead_ms": round(sum(run["overhead_ms"] for run in runs) / len(runs), 3),
        },
    }


def summarize_taxonomy(episodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for profile in PROFILE_SPECS:
        for fault_class in FAULT_CLASSES:
            group = [
                ep
                for ep in episodes
                if ep["profile_key"] == profile["key"] and ep["fault_class"] == fault_class
            ]
            recovered = [ep for ep in group if ep["recovered"]]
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
                    "profile": profile["label"],
                    "profile_key": profile["key"],
                    "fault_class": fault_class,
                    "episodes": len(group),
                    "fault_detected": sum(1 for ep in group if ep["fault_detected"]),
                    "recovered": len(recovered),
                    "recovery_rate": round(len(recovered) / len(group), 4) if group else 0.0,
                    "mean_retries_recovered": round(sum(retry_values) / len(retry_values), 3)
                    if retry_values
                    else None,
                    "retry_distribution": distribution,
                    "mean_iterations_recovered": round(
                        sum(ep["iterations"] for ep in recovered) / len(recovered), 3
                    )
                    if recovered
                    else None,
                }
            )
    return rows


def summarize_overall(episodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for profile in PROFILE_SPECS:
        group = [ep for ep in episodes if ep["profile_key"] == profile["key"]]
        recovered = [ep for ep in group if ep["recovered"]]
        retry_values = [
            ep["recovery_retries"] for ep in recovered if ep["recovery_retries"] is not None
        ]
        rows.append(
            {
                "profile": profile["label"],
                "profile_key": profile["key"],
                "episodes": len(group),
                "fault_detected": sum(1 for ep in group if ep["fault_detected"]),
                "recovered": len(recovered),
                "recovery_rate": round(len(recovered) / len(group), 4) if group else 0.0,
                "mean_retries_recovered": round(sum(retry_values) / len(retry_values), 3)
                if retry_values
                else None,
                "mean_episode_wall_clock_ms": round(
                    sum(ep["wall_clock_ms"] for ep in group) / len(group), 3
                )
                if group
                else None,
            }
        )
    return rows


def run_study(
    output_path: str,
    memory_limit: str = "256MB",
    work_root: str = None,
) -> Dict[str, Any]:
    from benchmarks.orchestrator import collect_hardware_manifest

    started_at = time.time()
    temp_context = None
    if work_root is None:
        temp_context = tempfile.TemporaryDirectory(prefix="hexanna_reliability_")
        work_root = temp_context.name
    os.makedirs(work_root, exist_ok=True)
    try:
        dataset = write_orders_dataset(os.path.join(work_root, "dataset"))
        episodes_spec = build_episodes(dataset["path"])
        measured_episodes: List[Dict[str, Any]] = []
        for episode in episodes_spec:
            measured_episodes.append(run_episode(episode, work_root, memory_limit=memory_limit))
        taxonomy = summarize_taxonomy(measured_episodes)
        overall = summarize_overall(measured_episodes)
        breakers = run_circuit_breaker_matrix(dataset["path"], work_root)
        control = run_control_runs(dataset["path"], work_root)

        results: Dict[str, Any] = {
            "metadata": {
                "timestamp": started_at,
                "git_commit": collect_hardware_manifest().get("git_commit"),
                "hardware": collect_hardware_manifest(),
                "protocol": (
                    "Each fault episode executes in the real HexannaRuntime with typed DuckDB tools "
                    "and a deterministic replay gateway. Zero-row outputs are surfaced as empty_result "
                    "faults by the harness wrapper. Circuit-breaker probes run against the real runtime "
                    "with ResourcePolicy defaults. Replay profiles are synthetic deterministic turn "
                    "schedules, not live model measurements."
                ),
                "seeds": {spec["key"]: spec["seed"] for spec in PROFILE_SPECS},
                "profiles": [
                    {
                        "key": spec["key"],
                        "label": spec["label"],
                        "seed": spec["seed"],
                        "one_retry_probability": spec["one_retry_probability"],
                        "two_retry_probability": spec["two_retry_probability"],
                    }
                    for spec in PROFILE_SPECS
                ],
                "dataset": {
                    "rows": dataset["rows"],
                    "columns": dataset["columns"],
                    "sha256": dataset["sha256"],
                },
                "memory_limit": memory_limit,
                "episodes_per_class": 6,
                "fault_classes": list(FAULT_CLASSES),
                "live_model_endpoints": {
                    "status": "not_measured",
                    "reason": "No live model credentials were available; profiles use documented deterministic replay corpora.",
                },
            },
            "taxonomy": taxonomy,
            "overall": overall,
            "circuit_breakers": breakers,
            "control": control,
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
    parser = argparse.ArgumentParser(description="Run seeded Tier 2 reliability study.")
    parser.add_argument(
        "--output",
        default=os.path.join(REPO_ROOT, "benchmarks", "results", "reliability_benchmarks.json"),
    )
    parser.add_argument("--memory-limit", default="256MB")
    parser.add_argument("--work-root", default=None)
    args = parser.parse_args()
    results = run_study(args.output, memory_limit=args.memory_limit, work_root=args.work_root)
    print(f"[*] Wrote reliability results to {args.output}")
    for row in results["overall"]:
        print(
            f"[*] {row['profile']}: recovered {row['recovered']}/{row['episodes']} "
            f"({row['recovery_rate'] * 100:.1f}%)"
        )
    for breaker in results["circuit_breakers"]:
        print(
            f"[*] breaker {breaker['trigger']}: tripped={breaker['tripped']} "
            f"api_calls={breaker['api_calls_observed']} expected={breaker['expected_threshold']}"
        )


if __name__ == "__main__":
    main()
