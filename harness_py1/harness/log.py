"""Uniform console output so the three backends can be compared line by line."""

from __future__ import annotations

import csv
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
    "service_tier",
    "speed",
]


class Log:
    def __init__(self, backend: str) -> None:
        self.backend = backend
        self.cost_csv = COST_CSV
        print(f"{GREEN}================================")
        print(f"*****   backend: {backend}   ")
        print(f"================================{RESET}")
        # One-time setup: runs here, not on every cost() call.
        self._prepare_cost_csv()

    def _prepare_cost_csv(self) -> None:
        """Locate the cost CSV, move aside a file with an old header, and write the header
        if the file is new or empty. Runs once from __init__. Never raises."""
        try:
            self.cost_csv.parent.mkdir(parents=True, exist_ok=True)
            if self.cost_csv.exists() and self.cost_csv.stat().st_size > 0:
                with self.cost_csv.open(newline="", encoding="utf-8") as f:
                    existing = next(csv.reader(f), [])
                if existing != COST_COLUMNS:
                    # Old schema: move it aside so rows never sit under the wrong header.
                    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                    archived = self.cost_csv.with_name(
                        f"{self.cost_csv.stem}_old_{stamp}{self.cost_csv.suffix}")
                    self.cost_csv.rename(archived)
                    self.info(f"cost log header changed; old file moved to {archived.name}")
            if not self.cost_csv.exists() or self.cost_csv.stat().st_size == 0:
                with self.cost_csv.open("w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(COST_COLUMNS)
        except Exception as exc:  # a logging failure must not abort the run
            self._safe_info(f"cost log setup failed: {exc}")

    def cost(self, caller: str, session_id: str, values: Dict[str, Any]) -> None:
        """Append one row to the cost CSV. Missing fields stay blank. Never raises."""
        try:
            row = {"caller": caller, "session_id": session_id,
                   "time_stamp": datetime.now().astimezone().isoformat(timespec="seconds"),
                   **values}
            fields = ["" if row.get(c) is None else row[c] for c in COST_COLUMNS]
            with self.cost_csv.open("a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(fields)
        except Exception as exc:  # a logging failure must not abort the run
            self._safe_info(f"cost log not written: {exc}")

    def _safe_info(self, msg: str) -> None:
        try:
            self.info(msg)
        except Exception:
            pass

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
