import json
import os
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, List, Optional

from hexanna.domain.policies import ResourcePolicy
from hexanna.ports.llm_gateway import ILLMGateway


def _resolve_api_key(api_key: Optional[str]) -> str:
    return (
        api_key
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("OPENCODE_GO_API_KEY")
        or ""
    )


def _resolve_base_url(base_url: Optional[str]) -> str:
    return (
        base_url
        or os.getenv("ANTHROPIC_BASE_URL")
        or os.getenv("OPENCODE_GO_ANTHROPIC_BASE_URL")
        or "https://api.anthropic.com/v1"
    ).rstrip("/")


def _convert_tools(tools_schema: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    converted: List[Dict[str, Any]] = []
    for tool in tools_schema or []:
        if tool.get("type") == "function":
            function = tool.get("function") or {}
            name = function.get("name")
            description = function.get("description", "")
            parameters = function.get("parameters") or {
                "type": "object",
                "properties": {},
            }
        else:
            name = tool.get("name")
            description = tool.get("description", "")
            parameters = tool.get("input_schema") or {
                "type": "object",
                "properties": {},
            }
        if not name:
            continue
        converted.append(
            {
                "name": name,
                "description": description,
                "input_schema": parameters,
            }
        )
    return converted


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    if content is None:
        return ""
    return str(content)


def _convert_messages(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    system_parts: List[str] = []
    anthropic_messages: List[Dict[str, Any]] = []
    last_was_tool_result = False

    for message in messages:
        role = message.get("role")
        if role == "system":
            text = _content_to_text(message.get("content"))
            if text:
                system_parts.append(text)
            continue

        if role == "user":
            text = _content_to_text(message.get("content"))
            anthropic_messages.append(
                {"role": "user", "content": [{"type": "text", "text": text}]}
            )
            last_was_tool_result = False
            continue

        if role == "assistant":
            blocks: List[Dict[str, Any]] = []
            text = _content_to_text(message.get("content"))
            if text:
                blocks.append({"type": "text", "text": text})
            for tool_call in message.get("tool_calls") or []:
                if "function" in tool_call:
                    function = tool_call.get("function") or {}
                    name = function.get("name")
                    raw_arguments = function.get("arguments", "{}")
                    if isinstance(raw_arguments, str):
                        try:
                            arguments = json.loads(raw_arguments)
                        except json.JSONDecodeError:
                            arguments = {}
                    else:
                        arguments = raw_arguments or {}
                else:
                    name = tool_call.get("name")
                    arguments = tool_call.get("arguments") or {}
                    if isinstance(arguments, str):
                        try:
                            arguments = json.loads(arguments)
                        except json.JSONDecodeError:
                            arguments = {}
                if not name:
                    continue
                blocks.append(
                    {
                        "type": "tool_use",
                        "id": tool_call.get("id", f"toolu_{len(blocks)}"),
                        "name": name,
                        "input": arguments if isinstance(arguments, dict) else {},
                    }
                )
            if blocks:
                anthropic_messages.append({"role": "assistant", "content": blocks})
            last_was_tool_result = False
            continue

        if role == "tool":
            block = {
                "type": "tool_result",
                "tool_use_id": message.get("tool_call_id", ""),
                "content": _content_to_text(message.get("content")),
            }
            if last_was_tool_result and anthropic_messages:
                anthropic_messages[-1]["content"].append(block)
            else:
                anthropic_messages.append({"role": "user", "content": [block]})
            last_was_tool_result = True

    result: Dict[str, Any] = {"messages": anthropic_messages}
    if system_parts:
        result["system"] = "\n\n".join(system_parts)
    return result


class AnthropicGateway(ILLMGateway):
    """Minimal Anthropic Messages API gateway for tool-calling agents."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model_name: str = "claude-haiku-5-5",
        timeout: Optional[float] = None,
        max_tokens: int = 1024,
        max_retries: int = 3,
        backoff_seconds: float = 2.0,
        session_id: Optional[str] = None,
    ):
        self.api_key = _resolve_api_key(api_key)
        if not self.api_key:
            raise ValueError("Anthropic API key is required.")
        self.base_url = _resolve_base_url(base_url)
        self.session_id = session_id or f"hexanna-{uuid.uuid4().hex}"
        self.model_name = model_name
        self.timeout = timeout or ResourcePolicy.api_request_timeout
        self.max_tokens = max_tokens
        self.max_retries = max(1, max_retries)
        self.backoff_seconds = backoff_seconds

    def _build_payload(
        self,
        messages: List[Dict[str, Any]],
        tools_schema: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        converted = _convert_messages(messages)
        payload: Dict[str, Any] = {
            "model": self.model_name,
            "max_tokens": self.max_tokens,
            "messages": converted["messages"],
        }
        if converted.get("system"):
            payload["system"] = converted["system"]
        tools = _convert_tools(tools_schema)
        if tools:
            payload["tools"] = tools
        return payload

    def _parse_response(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        texts: List[str] = []
        tool_calls: List[Dict[str, Any]] = []
        for block in payload.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                texts.append(str(block.get("text", "")))
            elif block.get("type") == "tool_use":
                tool_calls.append(
                    {
                        "id": block.get("id", ""),
                        "name": block.get("name", ""),
                        "arguments": block.get("input") or {},
                    }
                )
        usage = payload.get("usage") or {}
        prompt_tokens = int(usage.get("input_tokens") or 0)
        completion_tokens = int(usage.get("output_tokens") or 0)
        return {
            "role": "assistant",
            "content": "\n".join(texts),
            "tool_calls": tool_calls,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def call_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools_schema: List[Dict[str, Any]],
        temperature: float = 0.0,
    ) -> Dict[str, Any]:
        payload = self._build_payload(messages, tools_schema)
        url = self.base_url + "/messages"
        request_body = json.dumps(payload).encode("utf-8")
        last_error: Optional[BaseException] = None
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "User-Agent": "hexanna-iivx/0.1.0",
        }
        if "opencode.ai" in self.base_url:
            headers["x-opencode-session"] = self.session_id
        for attempt in range(self.max_retries):
            request = urllib.request.Request(
                url,
                data=request_body,
                method="POST",
                headers=headers,
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    response_payload = json.loads(response.read().decode("utf-8"))
                return self._parse_response(response_payload)
            except urllib.error.HTTPError as err:
                body = err.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(
                    f"Anthropic request failed with HTTP {err.code}: {body[:400]}"
                )
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
                last_error = RuntimeError(f"Anthropic request failed: {err}")
            if attempt < self.max_retries - 1:
                time.sleep(min(self.backoff_seconds * (2 ** attempt), 10.0))
        if isinstance(last_error, RuntimeError):
            raise last_error
        raise RuntimeError("Anthropic request failed.")
