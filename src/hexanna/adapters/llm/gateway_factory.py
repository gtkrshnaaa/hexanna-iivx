import os
from typing import Any, Optional

from hexanna.adapters.llm.anthropic_client import AnthropicGateway
from hexanna.adapters.llm.openai_client import OpenAIGateway


def create_gateway(
    model_name: str,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    **kwargs: Any,
):
    if "claude" in model_name.lower():
        resolved_key = (
            api_key
            or os.getenv("ANTHROPIC_API_KEY")
            or os.getenv("OPENCODE_GO_API_KEY")
        )
        resolved_url = (
            base_url
            or os.getenv("ANTHROPIC_BASE_URL")
            or os.getenv("OPENCODE_GO_ANTHROPIC_BASE_URL")
        )
        return AnthropicGateway(
            api_key=resolved_key,
            base_url=resolved_url,
            model_name=model_name,
            **kwargs,
        )
    return OpenAIGateway(
        api_key=api_key,
        base_url=base_url,
        model_name=model_name,
        **kwargs,
    )
