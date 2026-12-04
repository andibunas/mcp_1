"""Stub backend: scripted model, no network, no cost.

Turn 1 asks for the echo tool with the prompt as its input.
Turn 2 reports the tool result and stops.
Use it to check the loop and tools before spending any tokens.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from ..log import Log
from ..loop import run_manual_loop


def run(prompt: str, max_turns: int, model: Optional[str], log: Log) -> Optional[str]:
    def step(messages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], str, Optional[object]]:
        if len(messages) == 1:  # only the user prompt so far
            block = {"type": "tool_use", "id": "stub_1", "name": "echo", "input": {"text": prompt}}
            return [{"type": "text", "text": "Calling echo."}, block], "tool_use", {"input_tokens": 0, "output_tokens": 0}
        last_result = messages[-1]["content"][0]["content"]
        return [{"type": "text", "text": f"Stub done. Tool returned: {last_result}"}], "end_turn", None

    return run_manual_loop(step, prompt, max_turns, log)
