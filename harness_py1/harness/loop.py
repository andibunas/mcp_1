"""Manual agent loop, shared by the stub and anthropic backends.

The harness owns the loop: call the model, run any tool_use blocks, feed
tool_result blocks back, repeat until the model stops asking for tools or
max_turns is reached.

A backend supplies `step(messages) -> (content_blocks, stop_reason, usage)`.
The agent-sdk backend does not use this loop; the SDK runs its own.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

from . import tools
from .log import Log

Message = Dict[str, Any]
Step = Callable[[List[Message]], Tuple[List[Dict[str, Any]], str, Optional[object]]]


def run_manual_loop(step: Step, prompt: str, max_turns: int, log: Log) -> Optional[str]:
    messages: List[Message] = [{"role": "user", "content": prompt}]

    for turn in range(1, max_turns + 1):
        log.turn(turn)
        content, stop_reason, usage = step(messages)
        log.usage(usage)
        messages.append({"role": "assistant", "content": content})

        for block in content:
            if block.get("type") == "text" and block.get("text"):
                log.assistant_text(block["text"])

        if stop_reason != "tool_use":
            return "".join(b.get("text", "") for b in content if b.get("type") == "text") or None

        results = []
        for block in content:
            if block.get("type") != "tool_use":
                continue
            log.tool_call(block["name"], block["input"])
            output, is_error = tools.execute(block["name"], block["input"])
            log.tool_result(block["name"], output, is_error)
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block["id"],
                    "content": output,
                    "is_error": is_error,
                }
            )
        messages.append({"role": "user", "content": results})

    log.info(f"stopped: reached --max-turns={max_turns}")
    return None
