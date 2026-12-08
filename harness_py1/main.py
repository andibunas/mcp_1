"""Run one prompt through a chosen backend.

  python main.py --backend stub --prompt "hello"        # no network, no cost
  python main.py --backend anthropic --prompt "..."     # needs ANTHROPIC_API_KEY
  python main.py --backend agent-sdk --prompt "..."     # API key or `claude login`
"""

from __future__ import annotations

import argparse
import os
import sys

from harness.backends import BACKENDS
from harness.log import Log


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="harness_py1 agent loop")
    parser.add_argument("--backend", choices=sorted(BACKENDS), default="stub")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--model", default=None, help="override the backend's default model")
    args = parser.parse_args(argv)

    log = Log(args.backend)
    result = BACKENDS[args.backend](args.prompt, args.max_turns, args.model, log)
    log.final(result)
    return 0 if result is not None else 1

print(f"Running harness_py1 main.py with Python {sys.version.split()[0]} and file: {__file__} name:{__name__}")
print(f"anthropic backend: using key {os.environ.get("ANTHROPIC_API_KEY")} ")



if __name__ == "__main__":
    sys.exit(main())
