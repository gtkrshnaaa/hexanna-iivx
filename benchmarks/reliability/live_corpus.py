"""Live-model fault-injection corpus and expected aggregates for Tier 2."""

import csv
import os
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List

from benchmarks.reliability.corpus import FAULT_CLASSES, _fault_and_fix_sql

LIVE_MODELS = (
    {
        "key": "deepseek_v4_1_flash",
        "label": "DeepSeek V4.1 Flash",
        "model_name": "deepseek-v4.1-flash",
        "protocol": "openai_chat_completions",
        "open_weights": True,
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url_env": "DEEPSEEK_BASE_URL",
        "input_price_per_million": 0.15,
        "output_price_per_million": 0.60,
    },
    {
        "key": "claude_haiku_5_5",
        "label": "Claude Haiku 5.5",
        "model_name": "claude-haiku-5-5",
        "protocol": "anthropic_messages",
        "open_weights": False,
        "api_key_env": "ANTHROPIC_API_KEY",
        "base_url_env": "ANTHROPIC_BASE_URL",
        "input_price_per_million": 0.10,
        "output_price_per_million": 0.50,
    },
)


def select_models(model_keys: List[str] = None) -> List[Dict[str, Any]]:
    if not model_keys:
        return list(LIVE_MODELS)
    wanted = set(model_keys)
    models = [spec for spec in LIVE_MODELS if spec["key"] in wanted]
    if len(models) != len(wanted):
        known = ", ".join(spec["key"] for spec in LIVE_MODELS)
        raise ValueError(f"Unknown live model key. Valid keys: {known}")
    return models


def build_live_episodes(
    dataset_path: str,
    scenarios_per_class: int = 6,
    models: List[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    selected = models or list(LIVE_MODELS)
    episodes: List[Dict[str, Any]] = []
    for model in selected:
        for fault_class in FAULT_CLASSES:
            for scenario in range(scenarios_per_class):
                sql = _fault_and_fix_sql(fault_class, scenario, dataset_path)
                episodes.append(
                    {
                        "model_key": model["key"],
                        "model_label": model["label"],
                        "fault_class": fault_class,
                        "scenario": scenario,
                        "fault_sql": sql["fault_sql"],
                        "reference_fix_sql": sql["fix_sql"],
                    }
                )
    return episodes


def _money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def compute_expected_status_aggregates(dataset_path: str) -> Dict[str, Dict[str, Any]]:
    grouped: Dict[str, List[Any]] = defaultdict(lambda: [0, Decimal("0")])
    with open(dataset_path, "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            bucket = grouped[row["status"]]
            bucket[0] += 1
            bucket[1] += Decimal(row["amount"])
    return {
        status: {"order_count": values[0], "total_amount": _money(values[1])}
        for status, values in sorted(grouped.items())
    }


def verify_status_output(output_path: str, expected: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    if not os.path.exists(output_path):
        return {"semantic_verified": False, "reason": "output file missing", "observed_statuses": []}
    import pyarrow.parquet as pq

    rows = pq.read_table(output_path).to_pylist()
    observed = {}
    for row in rows:
        status = row.get("status")
        if status is None:
            continue
        observed[str(status)] = row
    observed_statuses = sorted(observed.keys())
    if observed_statuses != sorted(expected.keys()):
        return {
            "semantic_verified": False,
            "reason": f"status set mismatch: {observed_statuses}",
            "observed_statuses": observed_statuses,
        }
    for status, expected_values in expected.items():
        row = observed[status]
        if "order_count" not in row or "total_amount" not in row:
            return {
                "semantic_verified": False,
                "reason": "missing order_count or total_amount column",
                "observed_statuses": observed_statuses,
            }
        count_value = int(row["order_count"])
        amount_value = Decimal(str(row["total_amount"])).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if count_value != expected_values["order_count"]:
            return {
                "semantic_verified": False,
                "reason": f"order_count mismatch for {status}",
                "observed_statuses": observed_statuses,
            }
        if amount_value != Decimal(expected_values["total_amount"]):
            return {
                "semantic_verified": False,
                "reason": f"total_amount mismatch for {status}",
                "observed_statuses": observed_statuses,
            }
    return {
        "semantic_verified": True,
        "reason": "verified",
        "observed_statuses": observed_statuses,
    }
