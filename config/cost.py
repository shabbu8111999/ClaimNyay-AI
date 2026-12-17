"""Track claude token usage and cost per call, with a running session total."""
import threading

# USD per 1,000,000 tokens as (input, output). Update if Anthropic changes prices.
# haiku 5.5's low rate applies to prompts up to 100k tokens (fine for this app).
PRICING = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-haiku-4-5": (1.00, 5.00),
}

_lock = threading.Lock()
_totals = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_used": 0.0}

def record(model: str, input_tokens: int, output_tokens: int) -> dict:
    """Cost one call, add it to the running total, and print a line to the terminal."""
    in_price, out_price = PRICING.get(model, (0.0, 0.0))
    in_cost = input_tokens / 1_000_000 * in_price
    out_cost = output_tokens / 1_000_000 * out_price
    call_cost = in_cost + out_cost

    with _lock:
        _totals["calls"] += 1
        _totals["input_tokens"] += input_tokens
        _totals["output_tokens"] += output_tokens
        _totals["cost_usd"] += call_cost
        session = _totals["cost_usd"]
        calls = _totals["calls"]

    note = "" if model in PRICING else "  (unknown model -> priced at $0, add it to PRICING)  "
    print(
        f"[LLM cost] {model} | in {input_tokens} (${in_cost:.6f}) "
        f"+ out {output_tokens} (${out_cost:.6f}) = ${call_cost:.6f} | "
        f"session ${session:.6f} / {calls} call(s) {note}",
        flush=True,
    )
    return {"input_tokens": input_tokens, "output_tokens": output_tokens, "cost_usd": call_cost}

def totals() -> dict:
    """Running totals for this server session (resets when the server restarts)."""
    with _lock:
        return dict(_totals)