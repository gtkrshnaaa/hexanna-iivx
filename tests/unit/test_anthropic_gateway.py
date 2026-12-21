import http.server
import json
import threading

import pytest

from hexanna.adapters.llm.anthropic_client import AnthropicGateway
from hexanna.adapters.llm.gateway_factory import create_gateway
from hexanna.adapters.llm.openai_client import OpenAIGateway


class _Handler(http.server.BaseHTTPRequestHandler):
    requests = []
    responses = []
    status = 200

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        type(self).requests.append(
            {
                "path": self.path,
                "headers": {key.lower(): value for key, value in self.headers.items()},
                "body": body,
            }
        )
        if type(self).responses:
            payload = type(self).responses.pop(0)
        else:
            payload = {"error": "no response configured"}
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(type(self).status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        return


@pytest.fixture
def anthropic_server():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    _Handler.requests = []
    _Handler.responses = []
    _Handler.status = 200
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        yield f"http://{host}:{port}/v1", _Handler
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_anthropic_gateway_converts_tools_messages_and_parses_tool_use(anthropic_server):
    base_url, handler = anthropic_server
    handler.responses.append(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "content": [
                {"type": "text", "text": "Inspecting schema now."},
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "inspect_dataset_schema",
                    "input": {"file_path": "/tmp/orders.csv"},
                },
            ],
            "stop_reason": "tool_use",
            "usage": {"input_tokens": 120, "output_tokens": 18},
        }
    )
    gateway = AnthropicGateway(
        api_key="test-key",
        base_url=base_url,
        model_name="claude-haiku-5-5",
        max_tokens=512,
    )
    messages = [
        {"role": "system", "content": "You are a data agent."},
        {"role": "user", "content": "Inspect the orders schema."},
        {
            "role": "assistant",
            "content": "Checking first.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "inspect_dataset_schema",
                        "arguments": json.dumps({"file_path": "/tmp/orders.csv"}),
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "call_1",
            "name": "inspect_dataset_schema",
            "content": json.dumps({"total_rows": 36}),
        },
    ]
    tools = [
        {
            "type": "function",
            "function": {
                "name": "inspect_dataset_schema",
                "description": "Inspect a dataset.",
                "parameters": {
                    "type": "object",
                    "properties": {"file_path": {"type": "string"}},
                    "required": ["file_path"],
                },
            },
        }
    ]
    response = gateway.call_with_tools(messages, tools)
    assert len(handler.requests) == 1
    captured = handler.requests[0]
    assert captured["path"] == "/v1/messages"
    assert captured["headers"]["x-api-key"] == "test-key"
    assert captured["headers"]["anthropic-version"] == "2023-06-01"
    body = captured["body"]
    assert body["model"] == "claude-haiku-5-5"
    assert body["max_tokens"] == 512
    assert body["system"] == "You are a data agent."
    assert body["tools"][0]["name"] == "inspect_dataset_schema"
    assert body["tools"][0]["input_schema"]["required"] == ["file_path"]
    roles = [message["role"] for message in body["messages"]]
    assert roles == ["user", "assistant", "user"]
    assistant_blocks = body["messages"][1]["content"]
    assert any(block.get("type") == "tool_use" for block in assistant_blocks)
    tool_use = [block for block in assistant_blocks if block.get("type") == "tool_use"][0]
    assert tool_use["id"] == "call_1"
    assert tool_use["name"] == "inspect_dataset_schema"
    assert tool_use["input"] == {"file_path": "/tmp/orders.csv"}
    result_blocks = body["messages"][2]["content"]
    assert result_blocks == [
        {
            "type": "tool_result",
            "tool_use_id": "call_1",
            "content": json.dumps({"total_rows": 36}),
        }
    ]
    assert response["role"] == "assistant"
    assert response["content"] == "Inspecting schema now."
    assert response["tool_calls"] == [
        {
            "id": "toolu_1",
            "name": "inspect_dataset_schema",
            "arguments": {"file_path": "/tmp/orders.csv"},
        }
    ]
    assert response["usage"] == {
        "prompt_tokens": 120,
        "completion_tokens": 18,
        "total_tokens": 138,
    }


def test_anthropic_gateway_merges_consecutive_tool_results(anthropic_server):
    base_url, handler = anthropic_server
    handler.responses.append(
        {
            "id": "msg_text",
            "type": "message",
            "role": "assistant",
            "content": [{"type": "text", "text": "Done."}],
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 10, "output_tokens": 2},
        }
    )
    gateway = AnthropicGateway(
        api_key="test-key", base_url=base_url, model_name="claude-haiku-5-5"
    )
    messages = [
        {"role": "user", "content": "Run two inspections."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_a",
                    "type": "function",
                    "function": {"name": "t1", "arguments": "{}"},
                },
                {
                    "id": "call_b",
                    "type": "function",
                    "function": {"name": "t2", "arguments": "{}"},
                },
            ],
        },
        {"role": "tool", "tool_call_id": "call_a", "content": "result-a"},
        {"role": "tool", "tool_call_id": "call_b", "content": "result-b"},
    ]
    response = gateway.call_with_tools(messages, [])
    body = handler.requests[0]["body"]
    assert [message["role"] for message in body["messages"]] == ["user", "assistant", "user"]
    assert len(body["messages"][2]["content"]) == 2
    assert body["messages"][2]["content"][0]["tool_use_id"] == "call_a"
    assert body["messages"][2]["content"][1]["tool_use_id"] == "call_b"
    assert response["tool_calls"] == []


def test_gateway_factory_routes_claude_and_openai_compatible_models(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    claude = create_gateway("claude-haiku-5-5", base_url="http://127.0.0.1:9/v1")
    assert isinstance(claude, AnthropicGateway)
    deepseek = create_gateway(
        "deepseek-v4.1-flash",
        api_key="test-key",
        base_url="http://127.0.0.1:9/v1",
    )
    assert isinstance(deepseek, OpenAIGateway)


def test_anthropic_gateway_retries_transient_http_failure(anthropic_server):
    base_url, handler = anthropic_server
    handler.status = 500
    handler.responses.extend([{"error": "temporary"}, {"error": "temporary"}])
    gateway = AnthropicGateway(
        api_key="test-key",
        base_url=base_url,
        model_name="claude-haiku-5-5",
        max_retries=2,
        backoff_seconds=0.01,
    )
    with pytest.raises(RuntimeError):
        gateway.call_with_tools([{"role": "user", "content": "hi"}], [])
    assert len(handler.requests) == 2
