#!/usr/bin/env python3
"""Claude Code hook logger.

Registered for every hook event in .claude/settings.json. Reads the event JSON
from stdin, appends one summarized, masked JSON line to logs/hooks.jsonl, and
always exits 0 so it never blocks Claude.

Stdlib only. Compatible with Python 3.9+.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LOG_DIR = HERE / "logs"
LOG_FILE = LOG_DIR / "hooks.jsonl"
# RAW_LOG_FILE = LOG_DIR / "hooks-raw.jsonl"  # full, unmasked payloads; used only if write_raw() is enabled

MAX_STR = 2000      # characters kept per string
MAX_ITEMS = 50     # list items / dict keys kept per container
MAX_DEPTH = 6      # nesting levels kept
MASK = "***"

# Keys whose values are replaced with MASK, at any depth (case-insensitive).
SECRET_KEY = re.compile(
    r"api[_-]?key|token(?!s)|password|passwd|secret|authorization|credential|cookie",
    re.IGNORECASE,
)

# Fields copied to the top level of each record. Everything else goes under "data".
COMMON_FIELDS = (
    "session_id",
    "cwd",
    "permission_mode",
    "agent_id",
    "agent_type",
    "tool_name",
    "tool_use_id",
)


def mask_and_truncate(value: Any, depth: int = 0) -> Any:
    """Return a copy of value with secret keys masked and long values truncated."""
    if depth > MAX_DEPTH:
        return "<max depth>"
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in list(value.items())[:MAX_ITEMS]:
            key = str(key)
            out[key] = MASK if SECRET_KEY.search(key) else mask_and_truncate(item, depth + 1)
        if len(value) > MAX_ITEMS:
            out["<truncated>"] = f"{len(value) - MAX_ITEMS} more keys"
        return out
    if isinstance(value, list):
        out_list: list[Any] = [mask_and_truncate(item, depth + 1) for item in value[:MAX_ITEMS]]
        if len(value) > MAX_ITEMS:
            out_list.append(f"<{len(value) - MAX_ITEMS} more items>")
        return out_list
    if isinstance(value, str) and len(value) > MAX_STR:
        return value[:MAX_STR] + f"...<{len(value) - MAX_STR} more chars>"
    return value  # numbers, booleans, None, short strings


def build_record(payload: dict[str, Any]) -> dict[str, Any]:
    """Build the summarized log record for one hook event."""
    record: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "event": str(payload.get("hook_event_name", "unknown")),
    }
    for key in COMMON_FIELDS:
        if key in payload:
            record[key] = mask_and_truncate(payload[key])
    rest = {
        key: value
        for key, value in payload.items()
        if key not in COMMON_FIELDS and key != "hook_event_name"
    }
    record["data"] = mask_and_truncate(rest)
    return record


def append_line(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, indent=4) + "\n")


# def write_raw(payload: dict[str, Any]) -> None:
#     """Keep the full, unmasked payload. To enable: uncomment this function,
#     the RAW_LOG_FILE line above, and the write_raw(payload) call in main().
#     Raw payloads can contain secrets, so keep the file in the gitignored logs/ folder."""
#     append_line(RAW_LOG_FILE, {
#         "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
#         "event": str(payload.get("hook_event_name", "unknown")),
#         "payload": payload,
#     })


def main() -> int:
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            print("log_hook: empty stdin, nothing logged", file=sys.stderr)
            return 0
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            print("log_hook: payload is not a JSON object, nothing logged", file=sys.stderr)
            return 0
        append_line(LOG_FILE, build_record(payload))
        # write_raw(payload)
    except Exception as exc:  # never block Claude over a logging failure
        print(f"log_hook: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
