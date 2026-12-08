"""Uniform console output so the three backends can be compared line by line."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

RED = '\033[31m'
GREEN = '\033[32m'
YELLOW = '\033[33m'
BLUE = '\033[34m'
RESET = '\033[0m'

# harness/log.py -> parents[1] is the project root (harness_py1/)
COST_CSV = Path(__file__).resolve().parents[1] / "logs" / "running_cost.csv"
COST_COLUMNS = [
    "caller",
    "session_id",
    "time_stamp",
    "cost_usd",
    "input_tokens",
    "output_tokens",
    "thinking_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "ephemeral_1h_input_tokens",
    "fallback_credit",
]


class Log:
    def __init__(self, backend: str) -> None:
        self.backend = backend
        print(f"{GREEN}================================")
        print(f"*****   backend: {backend}   ")
        print(f"================================{RESET}")

    def cost(self, caller: str, session_id: str, values: Dict[str, Any]) -> None:
        """Append one row to COST_CSV. Missing fields stay blank. Never raises."""
        try:
            row = {"caller": caller, "session_id": session_id,
                   "time_stamp": datetime.now().astimezone().isoformat(timespec="seconds"),
                   **values}
            line = ",".join("" if row.get(c) is None else str(row[c]) for c in COST_COLUMNS)
            COST_CSV.parent.mkdir(parents=True, exist_ok=True)
            with COST_CSV.open("a", encoding="utf-8") as f:
                if f.tell() == 0:
                    f.write(",".join(COST_COLUMNS) + "\n")
                f.write(line + "\n")
        except Exception as exc:  # a logging failure must not abort the run
            self.info(f"cost log not written: {exc}")

    def turn(self, n: int) -> None:
        print(f"--- turn {n} ---")

    def assistant_text(self, text: str) -> None:
        print(f"[assistant] {text}")

    def tool_call(self, name: str, args: object) -> None:
        print(f"[tool_call] {name} {args}")

    def tool_result(self, name: str, output: str, is_error: bool) -> None:
        tag = "tool_error" if is_error else "tool_result"
        print(f"[{tag}] {name}: {output}")

    def usage(self, usage: Optional[object]) -> None:
        if usage is not None:
            print(f"[usage] {usage}")

    def info(self, msg: str) -> None:
        print(f"[info] {msg}")

    def final(self, text: Optional[str]) -> None:
        print(f"=== final ===\n{text if text is not None else '(no final answer)'}")
