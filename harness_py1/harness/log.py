"""Uniform console output so the three backends can be compared line by line."""

from __future__ import annotations

from typing import Optional

RED = '\033[31m'
GREEN = '\033[32m'
YELLOW = '\033[33m'
BLUE = '\033[34m'
RESET = '\033[0m'

class Log:
    def __init__(self, backend: str) -> None:
        self.backend = backend
        print(f"{GREEN}================================")
        print(f"*****   backend: {backend}   ")
        print(f"================================{RESET}")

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
