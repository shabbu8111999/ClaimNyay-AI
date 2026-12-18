"""Thin Anthropic client: the one place that picks the model and caps output cost."""
from functools import lru_cache
from anthropic import Anthropic

from config.cost import record
from config.settings import get_settings

@lru_cache
def get_client() -> Anthropic:
    """Create the client once. No API call happens here, so this is free."""
    return Anthropic(api_key=get_settings().anthropic_api_key)

def complete(system: str, user: str, max_tokens: int | None = None) -> str:
    """Send one message to Claude and return the text reply.
    
    This is the only function that spends credits, and only when called.
    """
    settings = get_settings()
    response = get_client().messages.create(
        model=settings.claude_model,
        max_tokens=max_tokens or settings.max_output_tokens,
        system=system,
        messages=[{"role":"user", "content":user}],
        thinking={"type": "disabled"},
    )
    record(settings.claude_model, response.usage.input_tokens, response.usage.output_tokens)
    # Newer Claude models may emit a reasoning block first, so take the text block(s).
    return "".join(b.text for b in response.content if getattr(b, "type", "") == "text")