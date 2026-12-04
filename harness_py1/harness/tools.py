"""Shared tool registry used by every backend.

Each tool is defined once here. The Anthropic backend sends the JSON schemas
to the Messages API; the Agent SDK backend wraps the same functions as an
in-process MCP server. Tools are sandboxed to WORKSPACE (the directory the
harness was launched from).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

WORKSPACE = Path(os.getcwd()).resolve()


@dataclass
class Tool:
    name: str
    description: str
    input_schema: Dict[str, Any]
    fn: Callable[[Dict[str, Any]], str]


def _safe_path(raw: str) -> Path:
    p = (WORKSPACE / raw).resolve()
    if not p.is_relative_to(WORKSPACE):
        raise ValueError(f"path escapes workspace: {raw}")
    return p


def _echo(args: Dict[str, Any]) -> str:
    return str(args["text"])


def _read_file(args: Dict[str, Any]) -> str:
    path = _safe_path(args["path"])
    text = path.read_text(encoding="utf-8")
    return text[:4000] + ("\n...[truncated]" if len(text) > 4000 else "")


def _list_dir(args: Dict[str, Any]) -> str:
    path = _safe_path(args.get("path", "."))
    entries = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
    return "\n".join(entries[:200]) or "(empty)"


TOOLS: List[Tool] = [
    Tool(
        name="echo",
        description="Return the given text unchanged. Useful for testing the tool loop.",
        input_schema={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        fn=_echo,
    ),
    Tool(
        name="read_file",
        description="Read a UTF-8 text file inside the workspace (first 4000 chars).",
        input_schema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path relative to the workspace."}},
            "required": ["path"],
        },
        fn=_read_file,
    ),
    Tool(
        name="list_dir",
        description="List entries of a directory inside the workspace.",
        input_schema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Relative directory; defaults to '.'."}},
        },
        fn=_list_dir,
    ),
]

_BY_NAME = {t.name: t for t in TOOLS}


def anthropic_specs() -> List[Dict[str, Any]]:
    """Tool definitions in the shape the Messages API expects."""
    return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in TOOLS]


def execute(name: str, args: Dict[str, Any]) -> Tuple[str, bool]:
    """Run a tool by name. Returns (output_text, is_error). Never raises."""
    tool = _BY_NAME.get(name)
    if tool is None:
        return f"unknown tool: {name}", True
    try:
        return tool.fn(args), False
    except KeyError as exc:
        return f"missing argument: {exc}", True
    except Exception as exc:  # tool errors go back to the model, not up the stack
        return f"{type(exc).__name__}: {exc}", True
