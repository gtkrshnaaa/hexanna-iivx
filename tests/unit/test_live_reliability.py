import os

import pytest

from benchmarks.reliability import live_runner
from benchmarks.reliability.corpus import FAULT_CLASSES, write_orders_dataset
from benchmarks.reliability.live_corpus import (
    build_live_episodes,
    compute_expected_status_aggregates,
    verify_status_output,
)


class _StubLiveGateway:
    def __init__(self):
        self.calls = 0

    def call_with_tools(self, messages, tools_schema, temperature=0.0):
        self.calls += 1
        objective = messages[1]["content"]
        start = objective.index("using the CSV dataset at '") + len(
            "using the CSV dataset at '"
        )
        dataset_path = objective[start : objective.index("'", start)]
        out_marker = "write the result to '"
        start = objective.index(out_marker) + len(out_marker)
        output_path = objective[start : objective.index("'", start)]
        if self.calls == 1:
            query = (
                f"SELECT status, COUNT(*) AS order_count, "
                f"ROUND(SUM(CAST(amount AS DECIMAL(12,2))), 2) AS total_amount "
                f"FROM read_csv_auto('{dataset_path}', header=true) "
                f"GROUP BY status ORDER BY status"
            )
            return {
                "role": "assistant",
                "content": "Correcting query after error.",
                "tool_calls": [
                    {
                        "id": "live_call_1",
                        "name": "execute_out_of_core_sql",
                        "arguments": {"query": query, "output_path": output_path},
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
            }
        return {
            "role": "assistant",
            "content": "Done.",
            "tool_calls": [],
            "usage": {"prompt_tokens": 30, "completion_tokens": 3, "total_tokens": 33},
        }


def test_live_corpus_builds_expected_episode_count_and_oracle(tmp_path):
    dataset = write_orders_dataset(str(tmp_path / "dataset"))
    expected = compute_expected_status_aggregates(dataset["path"])
    assert expected == {
        "cancelled": {"order_count": 12, "total_amount": "348.00"},
        "paid": {"order_count": 12, "total_amount": "315.00"},
        "pending": {"order_count": 12, "total_amount": "309.00"},
    }
    episodes = build_live_episodes(dataset["path"], scenarios_per_class=2)
    assert len(episodes) == 2 * len(FAULT_CLASSES) * 2
    assert {episode["model_key"] for episode in episodes} == {
        "deepseek_v4_1_flash",
        "claude_haiku_5_5",
    }


@pytest.mark.parametrize("fault_class", FAULT_CLASSES)
def test_run_live_episode_recovers_and_semantically_verifies(tmp_path, monkeypatch, fault_class):
    dataset = write_orders_dataset(str(tmp_path / "dataset"))
    episode = next(
        ep
        for ep in build_live_episodes(dataset["path"], scenarios_per_class=1)
        if ep["model_key"] == "deepseek_v4_1_flash" and ep["fault_class"] == fault_class
    )
    episode["dataset_path"] = dataset["path"]
    expected = compute_expected_status_aggregates(dataset["path"])
    stub = _StubLiveGateway()
    monkeypatch.setattr(live_runner, "create_gateway", lambda **kwargs: stub)
    model_spec = live_runner.LIVE_MODELS[0]
    measured = live_runner.run_live_episode(
        episode, model_spec, expected, str(tmp_path / "work"), memory_limit="256MB"
    )
    assert measured["fault_detected"] is True, measured
    assert measured["errors_observed"][0] == fault_class
    assert measured["recovered"] is True, measured
    assert measured["semantic_verified"] is True, measured
    assert measured["semantic_detail"]["reason"] == "verified"
    assert measured["forced_calls"] == 1
    assert measured["live_calls"] == 2
    assert measured["prompt_tokens"] == 130
    assert measured["completion_tokens"] == 23
    assert measured["estimated_cost_usd"] > 0
    assert measured["recovery_retries"] == 1
    assert measured["semantic_detail"]["observed_statuses"] == [
        "cancelled",
        "paid",
        "pending",
    ]
    assert verify_status_output(
        os.path.join(str(tmp_path / "work"), "missing.parquet"), expected
    )["semantic_verified"] is False
