import os

import pytest

from hexanna.adapters.llm.gateway_factory import create_gateway


def _credentials(prefix):
    base_url = os.getenv(f"{prefix}_BASE_URL")
    api_key = os.getenv(f"{prefix}_API_KEY")
    model = os.getenv(f"{prefix}_MODEL")
    if not base_url or not api_key or not model:
        return None
    return base_url, api_key, model


def _schema_tool():
    return [
        {
            "type": "function",
            "function": {
                "name": "inspect_dataset_schema",
                "description": "Inspect a local dataset schema.",
                "parameters": {
                    "type": "object",
                    "properties": {"file_path": {"type": "string"}},
                    "required": ["file_path"],
                },
            },
        }
    ]


@pytest.mark.parametrize("prefix", ["DEEPSEEK", "ANTHROPIC"])
def test_opencode_go_live_chat_and_tool_call(prefix):
    creds = _credentials(prefix)
    if not creds:
        pytest.skip(f"{prefix} live credentials not configured.")
    base_url, api_key, model = creds
    gateway = create_gateway(
        model_name=model,
        api_key=api_key,
        base_url=base_url,
    )
    chat = gateway.call_with_tools(
        [{"role": "user", "content": "Reply strictly with the single word READY."}],
        [],
    )
    assert chat["role"] == "assistant"
    assert "READY" in (chat["content"] or "").upper(), chat
    assert chat["usage"]["total_tokens"] > 0

    tool_response = gateway.call_with_tools(
        [
            {
                "role": "user",
                "content": (
                    "Inspect the schema for /tmp/orders.csv using the available tool. "
                    "Call inspect_dataset_schema with that path."
                ),
            }
        ],
        _schema_tool(),
    )
    assert tool_response["role"] == "assistant"
    assert tool_response["tool_calls"], tool_response
    call = tool_response["tool_calls"][0]
    assert call["name"] == "inspect_dataset_schema"
    assert call["arguments"].get("file_path") == "/tmp/orders.csv"
    assert tool_response["usage"]["total_tokens"] > 0
