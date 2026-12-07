# hook_logger plan

## Goal
Use Claude Code hooks to record info for every hook event that fires: when it happened, which event, which session, which tool, and a summary of its input and output. Logs are append-only JSON Lines so they are easy to grep and parse.

## Layout (proposed)
```
hook_logger/
  plan.md              this file
  README.md            how to enable the hooks and read the logs
  log_hook.py          the hook command: reads event JSON from stdin, appends one line to the log
  view_log.py          reads the log, filters by event/session/tool, prints a readable summary
  (hooks config)       written to .claude/settings.json (repo scope), not a separate example file
  logs/                created at runtime; gitignored
```

## Design
- **One hook command for all events.** `log_hook.py` is registered under every hook event, so no per-event scripts are needed. It reads the JSON payload from stdin, which Claude Code sends with `hook_event_name`, `session_id`, `cwd`, `transcript_path`, and event fields such as `tool_name`, `tool_input`, `tool_response`.
- **Never block Claude.** The script always exits 0, prints nothing to stdout, and writes errors to stderr. It has a short timeout in the hook config. A logging failure must not stop a tool call.
- **Log record** (one JSON object per line): `ts` (UTC ISO 8601), `event`, `session_id`, `cwd`, `tool_name` (if any), `tool_input` and `tool_response` (summarized, see below), `permission_mode` (if present). The raw payload can be kept in a second file if needed.
- **Size and secrets.** Long strings are truncated (for example to 2000 characters). Tool input can contain secrets, so the logs stay in a gitignored folder and the script masks common key patterns (`api_key`, `token`, `password`, `Authorization`) before writing.
- **Stdlib only.** No dependencies, so it runs with any Python 3 and needs no venv.
- **Viewer.** `view_log.py` supports `--event PreToolUse`, `--session <id>`, `--tool Bash`, `--tail 50`, and `--json` for raw output.
- **Registration.** `.claude/settings.json` lists all 34 events, each with `matcher: "*"` and the command `python3 "$CLAUDE_PROJECT_DIR/hook_logger/log_hook.py"`, timeout 10s.

## Events to cover
All 34 events in the Claude Code hooks docs (checked 2026-12-07), each with `matcher: "*"`.

## Steps
1. Check the current hook event names and payload fields in the Claude Code docs (or the `claude-code-guide` agent). Record any differences here.
2. Write `log_hook.py` with the record format, truncation, and masking above.
3. Write `view_log.py`.
4. Write `.claude/settings.json` and `README.md`.
5. Add `hook_logger/logs/` to `.gitignore`.
6. Verify (see below).
7. Run the code reviewer on the changed files (per the global CLAUDE.md) and report its verdict. Do not apply any FAIL fixes without asking.

## Verification
1. Pipe a sample payload into the script: `echo '{"hook_event_name":"PreToolUse","session_id":"t1","tool_name":"Bash","tool_input":{"command":"ls","api_key":"x"}}' | python3 hook_logger/log_hook.py`. Expected: one line in `logs/hooks.jsonl`, `api_key` masked, exit 0.
2. Send invalid JSON and an empty stdin. Expected: exit 0, error on stderr, no crash.
3. Run `python3 hook_logger/view_log.py --event PreToolUse --tail 5`. Expected: the recorded lines.
4. Enable the hooks in a scratch project, run a short Claude Code session with one tool call, and confirm that `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, and `Stop` all appear in the log.

## Decisions (confirmed by user)
1. Scope: this repo only (`.claude/settings.json`).
2. Location: new `hook_logger/` folder at the repo root.
3. Detail: summaries only. Full raw payload code is included but commented out (`write_raw`), to enable later.
4. Masking: key-based list as planned.

## Status
- Built: `log_hook.py`, `view_log.py`, `README.md`, `.claude/settings.json` (34 events), `.gitignore` entry for `hook_logger/logs/`.
- Tested: sample payloads (masking, truncation, empty and invalid stdin, non-object JSON), viewer filters, and py_compile. Exit code 0 in every case.
- Not yet run: a live Claude Code session. Needs a new session in this repo to confirm the hooks fire.
- Not committed. Commit notes need your confirmation first.
