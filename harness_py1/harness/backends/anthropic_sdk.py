"""Anthropic Python SDK backend: Messages API, harness-owned tool loop.

Auth: ANTHROPIC_API_KEY (Console API key). Billed per token at API rates.
"""

from __future__ import annotations

import os
import uuid
from typing import Any, Dict, List, Optional, Tuple
import json

from .. import tools
from ..log import Log
from ..loop import run_manual_loop

DEFAULT_MODEL = "claude-haiku-5-5"


def _log_debug(log: Log, resp: Any) -> None:
    """Dump the raw response for debugging. Never raises, so it cannot abort a run."""
    try:
        log.info(f"Anthropic response: {resp}")
        log.info(f"Anthropic response json: {json.dumps(resp.model_dump(mode='json'), indent=2)}")
    except Exception as exc:
        try:
            log.info(f"Anthropic response log not written: {exc}")
        except Exception:
            pass


def _usage_values(usage: Any) -> Dict[str, Any]:
    """Map one API response's usage to the CSV fields. Fields the API does not report stay None."""
    # thinking tokens are a breakdown of output_tokens, not an addition to it.
    details = getattr(usage, "output_tokens_details", None)
    cache_detail = getattr(usage, "cache_creation", None)
    return {
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "thinking_tokens": getattr(details, "thinking_tokens", None),
        "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", None),
        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", None),
        "ephemeral_1h_input_tokens": getattr(cache_detail, "ephemeral_1h_input_tokens", None),
        "service_tier": getattr(usage, "service_tier", None),
        "speed": getattr(usage, "speed", None),
    }


def _new_totals() -> Dict[str, int]:
    return {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0,
            "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0,
            "ephemeral_1h_input_tokens": 0}


def _add_totals(totals: Dict[str, int], values: Dict[str, Any]) -> None:
    for key in totals:
        value = values.get(key)
        # Only plain ints are summed; anything else is skipped so the total never raises.
        if isinstance(value, int) and not isinstance(value, bool):
            totals[key] += value


def run(prompt: str, max_turns: int, model: Optional[str], log: Log) -> Optional[str]:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit(
            "anthropic backend needs ANTHROPIC_API_KEY set (Claude Console API key). "
            "See README.md."
        )
    try:
        import anthropic
    except ImportError:
        raise SystemExit("anthropic package missing: pip install -r requirements.txt")

    client = anthropic.Anthropic()
    chosen = model or DEFAULT_MODEL
    specs = tools.anthropic_specs()
    session_id = str(uuid.uuid4())
    totals = _new_totals()
    calls = 0

    def step(messages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], str, Optional[object]]:
        nonlocal calls
        try:
            resp = client.messages.create(
                model=chosen,
                max_tokens=1024,
                tools=specs,
                messages=messages,
            )
            _log_debug(log, resp)
        except anthropic.AuthenticationError as e:
            print(f"Anthropic AuthenticationError: {e}")
            return [], "error", None
            # raise
        except anthropic.APIError as e:
            print(f"Anthropic APIError: {e}")
            raise
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
        # One row per API call. The Messages API reports no cost, so cost_usd stays blank.
        values = _usage_values(resp.usage)
        log.cost("anthropic", session_id, values)
        calls += 1
        _add_totals(totals, values)
        content = [block.model_dump(exclude_none=True) for block in resp.content]
        return content, resp.stop_reason, usage

    try:
        return run_manual_loop(step, prompt, max_turns, log)
    finally:
        # One summary row per run, after all calls; caller suffixed "_total".
        if calls:
            log.cost("anthropic_total", session_id, totals)
