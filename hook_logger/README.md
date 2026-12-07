# hook_logger

Logs every Claude Code hook event (all 34 types) to `hook_logger/logs/hooks.jsonl`, one JSON object per line.

## Enable
The hooks are registered in [.claude/settings.json](../.claude/settings.json) for this repo only. Start a new Claude Code session in this repo (or review the hooks with `/hooks`) so the settings load.

## Read the log
```
python3 hook_logger/view_log.py --tail 20
python3 hook_logger/view_log.py --event PreToolUse --tool Bash
python3 hook_logger/view_log.py --session <id-prefix> --json
```

## Record format
| Field | Notes |
|---|---|
| `ts` | UTC time the hook ran |
| `event` | hook event name, e.g. `PreToolUse` |
| `session_id`, `cwd`, `permission_mode`, `agent_id`, `agent_type`, `tool_name`, `tool_use_id` | copied from the payload when present |
| `data` | every other payload field (tool input and response, prompt, transcript path, and so on), summarized |

## Summaries and masking
- Strings over 500 characters are cut and marked with how many characters were dropped. Lists and dicts keep the first 50 items.
- Values under keys matching `api_key`, `token`, `password`, `secret`, `authorization`, `credential`, or `cookie` are replaced with `***`.
- Limitation: masking is by key name only. A secret inside a string, such as `export API_KEY=abc` in a Bash command, is not masked.

## Full raw payloads (off)
`log_hook.py` has the code for this, commented out. To turn it on, uncomment `RAW_LOG_FILE`, the `write_raw` function, and the `write_raw(payload)` call in `main()`. Raw entries go to `hook_logger/logs/hooks-raw.jsonl` and are unmasked, so they can contain secrets.

## Behavior
- The hook never blocks Claude. It always exits 0 and prints nothing to stdout. Errors go to stderr.
- Stdlib only. Runs with any Python 3.9+.
- `logs/` is gitignored.
