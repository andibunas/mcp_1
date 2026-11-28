#!/usr/bin/env python3
"""Print a greeting for the name given on the command line."""

import sys


def greet(name: str) -> str:
    return f"Hello bub you are {name}"


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: hello.py <name>", file=sys.stderr)
        return 1
    print(greet(sys.argv[1].strip()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
