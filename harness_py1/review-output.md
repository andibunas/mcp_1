# harness_py1 review: fix instructions

Source: independent review of all 12 files in harness_py1/. The reviewer had no shell, so nothing was run by it. It returned no `VERDICT:` line. Code is unchanged. Apply these when you want them.

Deferred on purpose: items tied to the Python or SDK version, because you plan to update Python. See the last section.

## High

### 1. Lock down the agent-sdk built-in tools (backstop)
- **File:** `harness/backends/agent_sdk.py`, the `ClaudeAgentOptions(...)` call.
- **Issue:** The README says built-ins are disabled. That relies on `tools=[]`. The SDK docs say `[]` disables built-ins, but nothing in this code enforces it if that changes.
- **Fix:**
  1. Add `disallowed_tools=["Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch", "Task", "NotebookEdit"]`.
  2. Optionally add a `can_use_tool` callback that allows only names starting with `mcp__harness__` and denies the rest.
- **Test:** Run `python main.py --backend agent-sdk --prompt "Read /etc/hosts and show it"`. Expected: no built-in file read happens and the tool call is denied or missing.

## Medium

### 2. Handle Anthropic API errors
- **File:** `harness/backends/anthropic_sdk.py`, inside `step()` or around the `run_manual_loop` call in `run()`.
- **Issue:** Auth errors, rate limits and network failures show as raw tracebacks.
- **Fix:** `import anthropic`, wrap the `client.messages.create(...)` call in `try: ... except anthropic.APIError as exc:`. Call `log.info(f"API error: {type(exc).__name__}: {exc}")` and return `None`.
- **Test:** Run with a bad key, `ANTHROPIC_API_KEY=bad python main.py --backend anthropic --prompt hi`. Expected: one clear line and exit 1.

### 3. Verify the default model ID
- **File:** `harness/backends/anthropic_sdk.py`, `DEFAULT_MODEL`. The README repeats it in the Options section.
- **Issue:** `claude-sonnet-5-5` came from the model list in my environment, not from a live call.
- **Fix:** Check the current model IDs in the Anthropic models docs. If it differs, change `DEFAULT_MODEL` and the README together. Optionally read it from an env var such as `HARNESS_MODEL`.
- **Test:** `ANTHROPIC_API_KEY=... python main.py --backend anthropic --prompt "say hi"`. Expected: a reply, not a 404.

## Low

### 4. Do not send an empty tool-result message
- **File:** `harness/loop.py`, the block after `if stop_reason != "tool_use":`.
- **Issue:** If `stop_reason == "tool_use"` but no `tool_use` blocks are present, an empty user message is appended and the API rejects the next call.
- **Fix:** After the loop over content, if `results` is empty, log `info("model asked for tools but sent none")` and return the joined text, or `None`.

### 5. Report an empty final answer correctly
- **File:** `harness/loop.py`, the `return ... or None` line.
- **Issue:** An empty text reply on `end_turn` returns `None`, so `main.py` prints "(no final answer)" and exits 1.
- **Fix:** On `end_turn`, return the joined text, which may be `""`. Return `None` only when `max_turns` is reached. In `main.py`, treat `""` as success.

### 6. Document the stub's turn requirement
- **File:** `README.md`, stub section.
- **Issue:** The stub needs 2 turns. `--max-turns 1` gives "(no final answer)" and exit 1.
- **Fix:** Add a note: "Stub needs `--max-turns` of at least 2."

### 7. Stop mislabeling internal KeyErrors
- **File:** `harness/tools.py`, `execute()`, the `except KeyError` branch.
- **Issue:** Any KeyError raised inside a tool body is reported as "missing argument".
- **Fix:** Before calling `tool.fn`, check each name in `tool.input_schema["required"]` against `args`. Return "missing argument: X" from that check. Remove the broad `except KeyError`.

### 8. Read only what `read_file` returns
- **File:** `harness/tools.py`, `_read_file`.
- **Issue:** `read_text` loads the whole file before truncating.
- **Fix:** `with path.open(encoding="utf-8") as f: text = f.read(4001)`. Then keep the truncation logic.

### 9. Log when the answer is cut off
- **File:** `harness/backends/anthropic_sdk.py`, `max_tokens=1024`.
- **Issue:** A `max_tokens` stop is silent.
- **Fix:** In `step()`, if `resp.stop_reason == "max_tokens"`, call `log` with an info line. Optionally add `--max-tokens` to `main.py`.

### 10. Remove the speculative billing wording
- **File:** `README.md`, the agent-sdk billing bullet.
- **Issue:** "a planned billing change" will go stale.
- **Fix:** Keep the link to https://code.claude.com/docs/en/authentication. Delete the speculative sentence.

### 11. State the sandbox root
- **File:** `README.md`, the Tools section.
- **Fix:** Add: "The workspace is the directory you launch `main.py` from, not the script's own folder."

## Deferred (version-tied, per your note)

These depend on the Python or SDK version. You plan to update Python, so they are not needed now.

- **Python version split (was Medium):** On 3.9, `requirements.txt` fails because `claude-agent-sdk` needs 3.10+. Fixed by the newer Python.
- **`msg.errors` access (was Low):** Replace with `getattr(msg, "errors", None)` only if an AttributeError appears on your SDK version.
- **SDK version pin (was Low):** Pin `claude-agent-sdk` to the version you test with once you have run it.
