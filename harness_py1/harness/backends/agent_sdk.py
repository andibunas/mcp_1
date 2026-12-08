"""Claude Agent SDK backend: the SDK runs the agent loop, the harness logs it.

Requires Python 3.10+ and the claude-agent-sdk package. The SDK bundles the
Claude Code CLI, which it launches as a subprocess.

Auth (checked by the SDK, not by this file):
  - ANTHROPIC_API_KEY set  -> billed per token at API rates. It overrides
    any claude login.
  - otherwise              -> uses your `claude login` (Pro/Max plan).
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .. import tools
from ..log import Log

SERVER_NAME = "harness"

temp_path = Path(__file__).resolve()
COST_CSV = Path(__file__).resolve().parents[2] / "logs" / "running_cost.csv"
COST_COLUMNS = [
    "time_stamps",
    "cost_usd",
    "input_tokens",
    "output_tokens",
    "thinking_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "ephemeral_1h_input_tokens",
    "fallback_credit",
]

print(f"agent-sdk backend: logging cost to {COST_CSV} (if SDK reports it)")

def _append_line(line: str) -> None:
    """Append one line to COST_CSV with bash echo, creating the file and header if needed."""
    COST_CSV.parent.mkdir(parents=True, exist_ok=True)
    if not COST_CSV.exists() or COST_CSV.stat().st_size == 0:
        subprocess.run(
            ["bash", "-c", 'echo "$1" >> "$2"', "bash", ",".join(COST_COLUMNS), str(COST_CSV)],
            check=True,
        )
    subprocess.run(["bash", "-c", 'echo "$1" >> "$2"', "bash", line, str(COST_CSV)], check=True)


def _append_line_python(line: str) -> None:
    """Same as _append_line, using Python file append instead of bash echo. Not called yet."""
    COST_CSV.parent.mkdir(parents=True, exist_ok=True)
    with COST_CSV.open("a", encoding="utf-8") as f:
        if f.tell() == 0:
            f.write(",".join(COST_COLUMNS) + "\n")
        f.write(line + "\n")


def _log_cost_row(msg: Any) -> None:
    """Append the run's cost and token usage. Fields the SDK does not report stay blank."""
    usage = msg.usage or {}
    cache_creation = usage.get("cache_creation") or {}
    output_details = usage.get("output_tokens_details") or {}
    values = [
        datetime.now().astimezone().isoformat(timespec="seconds"),
        msg.total_cost_usd,
        usage.get("input_tokens"),
        usage.get("output_tokens"),
        output_details.get("thinking_tokens"),
        usage.get("cache_creation_input_tokens"),
        usage.get("cache_read_input_tokens"),
        cache_creation.get("ephemeral_1h_input_tokens"),
        usage.get("fallback_credit"),
    ]
    _append_line(",".join("" if v is None else str(v) for v in values))


def _load_sdk() -> Any:
    if sys.version_info < (3, 10):
        raise SystemExit(
            f"agent-sdk backend needs Python 3.10+; this is {sys.version.split()[0]}. "
            "See README.md."
        )
    try:
        import claude_agent_sdk as sdk
    except ImportError:
        raise SystemExit("claude-agent-sdk missing: pip install -r requirements.txt")
    return sdk


def _wrap_tools(sdk: Any) -> list:
    """Expose harness tools as in-process MCP tools."""
    wrapped = []
    for t in tools.TOOLS:
        def make_handler(tool: tools.Tool):
            async def handler(args: dict) -> dict:
                output, is_error = tools.execute(tool.name, args)
                return {"content": [{"type": "text", "text": output}], "is_error": is_error}
            return handler

        wrapped.append(sdk.tool(t.name, t.description, t.input_schema)(make_handler(t)))
    return wrapped


def run(prompt: str, max_turns: int, model: Optional[str], log: Log) -> Optional[str]:
    sdk = _load_sdk()
    if os.environ.get("ANTHROPIC_API_KEY"):
        log.info("auth: ANTHROPIC_API_KEY is set -> API token billing")
    else:
        log.info("auth: no ANTHROPIC_API_KEY -> using `claude login` (plan credit)")

    server = sdk.create_sdk_mcp_server(name=SERVER_NAME, tools=_wrap_tools(sdk))
    options = sdk.ClaudeAgentOptions(
        # env={"ANTHROPIC_API_KEY": api_key},  # this would be used if we wanted to pass the key in
        tools=[],  # disable all built-in Claude Code tools; only harness tools
        mcp_servers={SERVER_NAME: server},
        allowed_tools=[f"mcp__{SERVER_NAME}__{t.name}" for t in tools.TOOLS],
        max_turns=max_turns,
        model=model,
    )

    async def go() -> Optional[str]:
        final: Optional[str] = None
        turn = 0
        async for msg in sdk.query(prompt=prompt, options=options):
            if isinstance(msg, sdk.AssistantMessage):
                turn += 1
                log.turn(turn)
                for block in msg.content:
                    if isinstance(block, sdk.TextBlock):
                        log.assistant_text(block.text)
                    elif isinstance(block, sdk.ToolUseBlock):
                        log.tool_call(block.name, block.input)
            elif isinstance(msg, sdk.ResultMessage):
                log.usage({"cost_usd": msg.total_cost_usd, "usage": msg.usage, "stop": msg.stop_reason})
                try:
                    _log_cost_row(msg)
                except Exception as exc:  # a logging failure must not abort the run
                    log.info(f"cost log not written: {exc}")
                if msg.is_error:
                    log.info(f"error: {msg.subtype} {msg.errors or ''}")
                final = msg.result
        return final

    return asyncio.run(go())
