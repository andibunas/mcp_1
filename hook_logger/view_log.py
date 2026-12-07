#!/usr/bin/env python3
"""Print a readable summary of logs/hooks.jsonl.

Usage:
  python3 hook_logger/view_log.py [--event NAME] [--session ID] [--tool NAME]
                                  [--tail N] [--json]

Filters are combined with AND. --session matches a prefix of the session id.
--tail N keeps the last N matching records. --json prints the raw JSON lines.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

LOG_FILE = Path(__file__).resolve().parent / "logs" / "hooks.jsonl"
SUMMARY_WIDTH = 120


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="View Claude Code hook logs.")
    parser.add_argument("--event", help="exact hook event name, e.g. PreToolUse")
    parser.add_argument("--session", help="session id prefix")
    parser.add_argument("--tool", help="exact tool name, e.g. Bash")
    parser.add_argument("--tail", type=int, help="show only the last N matching records")
    parser.add_argument("--json", action="store_true", help="print raw JSON lines")
    return parser.parse_args(argv)


def matches(record: dict[str, Any], args: argparse.Namespace) -> bool:
    if args.event and record.get("event") != args.event:
        return False
    if args.session and not str(record.get("session_id", "")).startswith(args.session):
        return False
    if args.tool and record.get("tool_name") != args.tool:
        return False
    return True


def summarize(record: dict[str, Any]) -> str:
    data = record.get("data", {})
    detail = data.get("tool_input", data) if isinstance(data, dict) else data
    text = json.dumps(detail, ensure_ascii=False)
    return text if len(text) <= SUMMARY_WIDTH else text[: SUMMARY_WIDTH - 3] + "..."


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if not LOG_FILE.exists():
        print(f"No log yet at {LOG_FILE}")
        return 0

    selected: list[tuple[str, dict[str, Any]]] = []
    bad_lines = 0
    with LOG_FILE.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                bad_lines += 1
                continue
            if isinstance(record, dict) and matches(record, args):
                selected.append((line, record))

    if args.tail is not None:
        selected = selected[-args.tail:] if args.tail > 0 else []

    for line, record in selected:
        if args.json:
            print(line)
            continue
        session = str(record.get("session_id", ""))[:8]
        tool = record.get("tool_name", "")
        print(f"{record.get('ts', '')}  {record.get('event', ''):<18}  {session:<8}  {tool:<12}  {summarize(record)}")

    if bad_lines:
        print(f"view_log: skipped {bad_lines} unreadable line(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
