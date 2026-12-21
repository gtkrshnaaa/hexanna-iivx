from decimal import Decimal

from hexanna.harness.context_builder import MetadataContextBuilder

def test_system_prompt_constraints():
    prompt = MetadataContextBuilder.build_system_prompt()
    assert "Hexanna IIVX" in prompt
    assert "NEVER request raw records" in prompt
    assert "out-of-core" in prompt

def test_format_tool_response():
    resp = MetadataContextBuilder.format_tool_response(
        tool_call_id="call_123",
        tool_name="inspect_dataset_schema",
        result={"rows": 1000, "columns": 4}
    )
    assert resp["role"] == "tool"
    assert resp["tool_call_id"] == "call_123"
    assert resp["name"] == "inspect_dataset_schema"
    assert '"rows": 1000' in resp["content"]


def test_format_tool_response_serializes_decimal_values():
    resp = MetadataContextBuilder.format_tool_response(
        tool_call_id="call_decimal",
        tool_name="profile_column_sketches",
        result={"min_val": Decimal("5.00"), "max_val": Decimal("999.99")},
    )
    assert '"min_val": "5.00"' in resp["content"]
    assert '"max_val": "999.99"' in resp["content"]
