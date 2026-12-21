"""Gateway wrapper that injects one forced faulty tool call before live model turns."""

from typing import Any, Dict, List

from hexanna.ports.llm_gateway import ILLMGateway


class FaultInjectedGateway(ILLMGateway):
    def __init__(self, inner: ILLMGateway, fault_query: str, output_path: str):
        self.inner = inner
        self.fault_query = fault_query
        self.output_path = output_path
        self.call_count = 0
        self.forced_calls = 0
        self.live_calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.gateway_errors: List[str] = []

    def call_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools_schema: List[Dict[str, Any]],
        temperature: float = 0.0,
    ) -> Dict[str, Any]:
        self.call_count += 1
        if self.call_count == 1:
            self.forced_calls += 1
            return {
                "role": "assistant",
                "content": "Forced initial faulty attempt.",
                "tool_calls": [
                    {
                        "id": "forced_fault_call_1",
                        "name": "execute_out_of_core_sql",
                        "arguments": {
                            "query": self.fault_query,
                            "output_path": self.output_path,
                        },
                    }
                ],
                "usage": {},
            }

        try:
            response = self.inner.call_with_tools(
                messages, tools_schema, temperature=temperature
            )
        except Exception as err:  # noqa: BLE001 - serialized as measured gateway failure
            self.gateway_errors.append(f"{type(err).__name__}: {err}")
            raise
        self.live_calls += 1
        usage = response.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
        total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.total_tokens += total_tokens
        return response
