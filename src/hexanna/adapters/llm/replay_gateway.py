"""Deterministic replay gateway for reproducible agent traces."""

import json
import os
from typing import Any, Dict, List, Optional

from hexanna.ports.llm_gateway import ILLMGateway


class ReplayTraceError(ValueError):
    """Raised when a replay trace file is missing or malformed."""


class ReplayGateway(ILLMGateway):
    def __init__(
        self,
        turns: List[Dict[str, Any]],
        model_profile: Optional[str] = None,
        objective: Optional[str] = None,
    ):
        if not isinstance(turns, list) or not turns:
            raise ReplayTraceError("Replay trace must contain a non-empty 'turns' list.")
        self._turns = turns
        self.model_profile = model_profile or "replay"
        self.objective = objective
        self.cursor = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    @classmethod
    def from_file(cls, path: str) -> "ReplayGateway":
        if not os.path.exists(path):
            raise ReplayTraceError(f"Replay trace not found: {path}")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError) as err:
            raise ReplayTraceError(f"Unable to read replay trace: {err}") from err
        if not isinstance(payload, dict):
            raise ReplayTraceError("Replay trace root must be a JSON object.")
        return cls(
            payload.get("turns", []),
            model_profile=payload.get("model_profile"),
            objective=payload.get("objective"),
        )

    @property
    def total_turns(self) -> int:
        return len(self._turns)

    @property
    def turns_consumed(self) -> int:
        return self.cursor

    def call_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools_schema: List[Dict[str, Any]],
        temperature: float = 0.0,
    ) -> Dict[str, Any]:
        self.prompt_tokens += max(1, len(str(messages) + str(tools_schema)) // 4)
        if self.cursor >= len(self._turns):
            return {"role": "assistant", "content": "Replay trace exhausted.", "tool_calls": []}

        turn = self._turns[self.cursor]
        self.cursor += 1
        if not isinstance(turn, dict):
            raise ReplayTraceError(f"Replay turn {self.cursor} must be an object.")

        tool_calls: List[Dict[str, Any]] = []
        for index, call in enumerate(turn.get("tool_calls", []), start=1):
            if not isinstance(call, dict) or "name" not in call:
                raise ReplayTraceError(f"Replay turn {self.cursor} has an invalid tool call.")
            arguments = call.get("arguments", {})
            if not isinstance(arguments, dict):
                raise ReplayTraceError(
                    f"Replay turn {self.cursor} tool call arguments must be an object."
                )
            tool_calls.append(
                {
                    "id": call.get("id", f"replay_{self.cursor}_{index}"),
                    "name": call["name"],
                    "arguments": arguments,
                }
            )

        response = {
            "role": "assistant",
            "content": turn.get("content", ""),
            "tool_calls": tool_calls,
        }
        self.completion_tokens += max(1, len(str(response)) // 4)
        return response

    def summary(self) -> Dict[str, Any]:
        return {
            "model_profile": self.model_profile,
            "turns_total": self.total_turns,
            "turns_consumed": self.turns_consumed,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
        }
