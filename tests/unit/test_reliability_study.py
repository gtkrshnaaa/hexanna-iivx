import json
import os

from benchmarks.reliability.corpus import FAULT_CLASSES, PROFILE_SPECS, build_episodes, write_orders_dataset
from benchmarks.reliability.run_reliability_study import run_study


def test_corpus_generation_is_deterministic(tmp_path):
    dataset_a = write_orders_dataset(str(tmp_path / "a"))
    dataset_b = write_orders_dataset(str(tmp_path / "b"))
    assert dataset_a["sha256"] == dataset_b["sha256"]
    assert dataset_a["rows"] == 36

    episodes_a = build_episodes(dataset_a["path"])
    episodes_b = build_episodes(dataset_b["path"])
    assert len(episodes_a) == len(episodes_b) == len(PROFILE_SPECS) * len(FAULT_CLASSES) * 6
    assert [(e["profile_key"], e["fault_class"], e["plan"]) for e in episodes_a] == [
        (e["profile_key"], e["fault_class"], e["plan"]) for e in episodes_b
    ]
    assert {e["fault_class"] for e in episodes_a} == set(FAULT_CLASSES)


def test_reliability_study_measures_taxonomy_and_breakers(tmp_path):
    output_path = tmp_path / "reliability.json"
    results = run_study(str(output_path))
    assert output_path.exists()

    loaded = json.loads(output_path.read_text(encoding="utf-8"))
    assert loaded["metadata"]["dataset"]["rows"] == 36
    assert loaded["metadata"]["live_model_endpoints"]["status"] == "not_measured"

    assert len(loaded["taxonomy"]) == len(PROFILE_SPECS) * len(FAULT_CLASSES)
    assert len(loaded["episodes"]) == len(PROFILE_SPECS) * len(FAULT_CLASSES) * 6
    for row in loaded["taxonomy"]:
        assert row["episodes"] == 6
        assert row["fault_detected"] == 6, row
        assert 0 <= row["recovered"] <= 6
    for row in loaded["overall"]:
        assert row["episodes"] == 24
        assert row["fault_detected"] == 24
        assert 0.0 <= row["recovery_rate"] <= 1.0

    breakers = {item["trigger"]: item for item in loaded["circuit_breakers"]}
    assert set(breakers) == {"cyclic_identical_calls", "consecutive_errors", "api_call_cap"}
    for item in breakers.values():
        assert item["tripped"] is True
        assert item["exception"] == "InfiniteLoopDetectedException"
        assert item["matches_expected_bound"] is True
    assert breakers["cyclic_identical_calls"]["api_calls_observed"] == 4
    assert breakers["consecutive_errors"]["api_calls_observed"] == 4
    assert breakers["api_call_cap"]["api_calls_observed"] == 15

    control = loaded["control"]["summary"]
    assert control["runs"] == 30
    assert control["successful"] == 30
    assert control["false_trips"] == 0
