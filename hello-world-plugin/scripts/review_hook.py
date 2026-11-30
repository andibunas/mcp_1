#!/usr/bin/env python3
"""PostToolUse hook: after a Write or Edit, run an independent review in a fresh
`claude -p` process and hand the verdict back to the main session as context.

The reviewer process receives only REQUIREMENTS.md (from the project folder) and
the path of the changed file. It never receives the main session's transcript.

Assumptions to verify on your Claude Code version:
  - `claude -p "<prompt>"` runs a non-interactive session and prints the reply.
  - The hook's stdin JSON has `tool_input.file_path` and `cwd`.
"""

import json
import os
import subprocess
import sys

REQUIREMENTS_FILE = "REQUIREMENTS.md"
RECURSION_GUARD = "CLAUDE_REVIEW_CHILD"


def emit(message: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": message,
        }
    }))


def main() -> int:
    # The review process is itself a Claude session with this plugin loaded.
    # Stop it from starting another review.
    if os.environ.get(RECURSION_GUARD) == "1":
        return 0

    event = json.load(sys.stdin)
    file_path = (event.get("tool_input") or {}).get("file_path")
    if not file_path:
        return 0

    project_dir = event.get("cwd") or os.getcwd()
    req_path = os.path.join(project_dir, REQUIREMENTS_FILE)
    if not os.path.exists(req_path):
        emit(f"Independent review skipped: {REQUIREMENTS_FILE} not found in the project.")
        return 0

    with open(req_path, encoding="utf-8") as fh:
        requirements = fh.read()

    prompt = (
        "You are an independent code reviewer. Review only the file listed below, "
        "and check it only against the requirements. Do not open notes, plans, "
        "transcripts, or logs. Cite file and line for each defect. "
        "The last line of your reply must be exactly VERDICT: PASS or VERDICT: FAIL.\n\n"
        f"REQUIREMENTS:\n{requirements}\n\nFILES:\n- {file_path}\n"
    )

    env = dict(os.environ, **{RECURSION_GUARD: "1"})
    try:
        result = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True, text=True, env=env, timeout=540, cwd=project_dir,
        )
        output = result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        emit(f"Independent review did not complete ({exc}). Ask the user how to proceed.")
        return 0

    if output.endswith("VERDICT: PASS"):
        emit(f"Independent review of {file_path}: PASS.")
    elif output.endswith("VERDICT: FAIL"):
        emit(
            f"Independent review of {file_path}: FAIL. Ask the user whether to fix "
            "these findings before continuing. Do not change the code without a yes.\n\n"
            + output
        )
    else:
        emit(
            f"Independent review of {file_path} produced no verdict. "
            "Ask the user how to proceed.\n\n" + output
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
