"""Anthropic Python SDK backend: Messages API, harness-owned tool loop.

Auth: ANTHROPIC_API_KEY (Console API key). Billed per token at API rates.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple

from .. import tools
from ..log import Log
from ..loop import run_manual_loop

DEFAULT_MODEL = "claude-sonnet-5-5"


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

    def step(messages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], str, Optional[object]]:
        try:
            resp = client.messages.create(
                model=chosen,
                max_tokens=1024,
                tools=specs,
                messages=messages,
            )
        except anthropic.AuthenticationError as e:
            print(f"Anthropic AuthenticationError: {e}")
            return [], "error", None
            # raise
        except anthropic.APIError as e:
            print(f"Anthropic APIError: {e}")
            raise
        content = [block.model_dump(exclude_none=True) for block in resp.content]
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
        return content, resp.stop_reason, usage

    return run_manual_loop(step, prompt, max_turns, log)
