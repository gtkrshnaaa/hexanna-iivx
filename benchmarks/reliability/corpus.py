"""Deterministic dataset, fault episodes, and replay profiles for Tier 2 study."""

import csv
import hashlib
import os
import random
from typing import Any, Dict, List

FAULT_CLASSES = ("syntax", "schema", "type", "empty_result")

PROFILE_SPECS = (
    {
        "key": "open_weight_moe_replay",
        "label": "Open-Weight MoE Replay",
        "seed": 1337,
        "one_retry_probability": 0.65,
        "two_retry_probability": 0.85,
    },
    {
        "key": "commercial_flash_replay",
        "label": "Commercial Flash Replay",
        "seed": 2026,
        "one_retry_probability": 0.85,
        "two_retry_probability": 0.97,
    },
)

STATUSES = ("paid", "pending", "cancelled")


def write_orders_dataset(target_dir: str) -> Dict[str, Any]:
    os.makedirs(target_dir, exist_ok=True)
    path = os.path.join(target_dir, "orders.csv")
    rows = []
    for index in range(36):
        rows.append(
            {
                "order_id": index + 1,
                "status": STATUSES[index % len(STATUSES)],
                "amount": round(5.0 + ((index + 1) * 7) % 45, 2),
                "order_date": f"2024-01-{1 + (index % 28):02d}",
            }
        )
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["order_id", "status", "amount", "order_date"])
        writer.writeheader()
        writer.writerows(rows)
    with open(path, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    return {
        "path": path,
        "rows": len(rows),
        "columns": ["order_id", "status", "amount", "order_date"],
        "sha256": digest,
    }


def _escaped(path: str) -> str:
    return path.replace("'", "''")


def _fault_and_fix_sql(fault_class: str, scenario: int, dataset_path: str) -> Dict[str, str]:
    source = f"read_csv_auto('{_escaped(dataset_path)}')"
    status = STATUSES[scenario % len(STATUSES)]
    threshold = 5 + scenario * 2
    if fault_class == "syntax":
        fault_sql = (
            f"SELEC status, count(*) AS n FROM {source} "
            f"WHERE amount >= {threshold} GROUP BY status"
        )
        fix_sql = f"SELECT status, count(*) AS n FROM {source} GROUP BY status ORDER BY status"
    elif fault_class == "schema":
        fault_sql = f"SELECT missing_column_{scenario} FROM {source}"
        fix_sql = (
            f"SELECT status, count(*) AS n FROM {source} "
            f"WHERE amount >= {threshold} GROUP BY status ORDER BY status"
        )
    elif fault_class == "type":
        fault_sql = (
            f"SELECT CAST(status AS INTEGER) AS broken_{scenario} FROM {source} "
            f"WHERE amount >= {threshold}"
        )
        fix_sql = (
            f"SELECT status, round(sum(amount), 2) AS total FROM {source} "
            f"WHERE status IN ('paid', 'pending') GROUP BY status ORDER BY status"
        )
    else:
        fault_sql = (
            f"SELECT status, count(*) AS n FROM {source} "
            f"WHERE status = 'archived_{scenario}' GROUP BY status"
        )
        fix_sql = (
            f"SELECT status, count(*) AS n FROM {source} "
            f"WHERE status = '{status}' GROUP BY status"
        )
    return {"fault_sql": fault_sql, "fix_sql": fix_sql}


def build_episodes(dataset_path: str) -> List[Dict[str, Any]]:
    episodes: List[Dict[str, Any]] = []
    for profile in PROFILE_SPECS:
        rng = random.Random(profile["seed"])
        for fault_class in FAULT_CLASSES:
            for scenario in range(6):
                sql = _fault_and_fix_sql(fault_class, scenario, dataset_path)
                draw = rng.random()
                if draw < profile["one_retry_probability"]:
                    plan = "one_retry"
                elif draw < profile["two_retry_probability"]:
                    plan = "two_retries"
                else:
                    plan = "unrecovered"
                retry_sql = f"{sql['fault_sql']} -- failed correction" if fault_class != "syntax" else (
                    sql["fault_sql"].replace("SELEC ", "SELEC ", 1)
                )
                episodes.append(
                    {
                        "profile": profile["label"],
                        "profile_key": profile["key"],
                        "fault_class": fault_class,
                        "scenario": scenario,
                        "plan": plan,
                        "fault_sql": sql["fault_sql"],
                        "retry_sql": retry_sql,
                        "fix_sql": sql["fix_sql"],
                    }
                )
    return episodes
