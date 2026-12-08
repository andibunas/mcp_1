# harness_py1 plan

## Context
A starting agent-loop harness in Python. One main loop, with a `--backend` flag that picks which model integration runs, so the three versions can be compared side by side. The README explains how each backend is triggered and what it requires.

## Layout
```
harness_py1/
  README.md              how each backend is triggered + requirements
  review-output.md       review findings with fix instructions (not yet applied)
  requirements.txt       anthropic, claude-agent-sdk
  main.py                CLI: --backend {stub,anthropic,agent-sdk}, --prompt, --max-turns, --model
  harness/
    loop.py              manual tool loop (stub + anthropic)
    tools.py             echo, read_file, list_dir; sandboxed to the launch directory
    log.py               console output, same format for every backend
    backends/
      stub.py            scripted model, no network, no cost
      anthropic_sdk.py   Anthropic Python SDK, Messages API; needs ANTHROPIC_API_KEY
      agent_sdk.py       Claude Agent SDK; SDK runs the loop; API key or `claude login`
```

## Design
- **stub**: turn 1 calls `echo` with the prompt; turn 2 reports the result. Checks the loop and tools without any tokens.
- **anthropic**: `messages.create` each turn. The harness executes `tool_use` blocks and returns `tool_result` blocks until the model stops asking for tools or `--max-turns` is reached. Default model `claude-sonnet-5-5`, overridable with `--model`. Fails fast if `ANTHROPIC_API_KEY` is missing.
- **agent-sdk**: `claude_agent_sdk.query()` runs the loop. Harness tools are exposed as an in-process MCP server. Built-in tools are disabled with `tools=[]`. Requires Python 3.10+. Uses `ANTHROPIC_API_KEY` if set (per-token billing), otherwise `claude login` (plan).
- Every backend logs turns, text, tool calls, tool results and usage in the same format.

## Auth and cost
| Backend | Needs an API key? | Billing |
|---|---|---|
| stub | No | Free |
| anthropic | **Yes** | Per token at API rates |
| agent-sdk | No (optional) | API key: per token. Without a key: `claude login` plan credit. An exported key overrides the login. |

## Status
- Built: all files above. Stub backend run and passes. Missing-key and wrong-Python paths give clear errors. Tool sandbox checked.
- Not run yet: `anthropic` and `agent-sdk` against the real API (needs a key or `claude login`).
- Review: the independent review returned no `VERDICT:` line. Findings and fix instructions are in `review-output.md`. Not applied yet, by decision. Version-tied items are deferred until Python is updated.
- Not committed. Commit notes need your confirmation first.

## Verification
1. `python main.py --backend stub --prompt "echo hello"` shows an `echo` tool call, its result, and the final line.
2. `env -u ANTHROPIC_API_KEY python main.py --backend anthropic --prompt hi` exits 1 with a clear message.
3. With a key or login: run `anthropic` and `agent-sdk` with a prompt that uses the tools, and compare the logs.
4. Apply the High and Medium items in `review-output.md`, then re-run the review.

---

## Change: cost logging in `Log`, with `caller` and `session_id` columns

### Goal
- The cost CSV writer lives in `harness/log.py` (`Log.cost`). Both the agent and anthropic flows call it.
- Python file append only. The bash echo writer is removed.
- First column is `caller`: `agent`, `anthropic`, or `anthropic_total`.
- Second column is `session_id`.

### Design
- Columns: `caller, session_id, time_stamp, cost_usd, input_tokens, output_tokens, thinking_tokens, cache_creation_input_tokens, cache_read_input_tokens, ephemeral_1h_input_tokens, fallback_credit, service_tier, speed`.
- `agent`: one row per run, from `ResultMessage`. `session_id` is the SDK session id. `cost_usd` is `total_cost_usd`.
- `anthropic`: one row per Messages API call, logged in `step()`. `session_id` is a per-run UUID. `cost_usd` is blank, because the API returns no cost.
- `anthropic_total`: one row per run, written in a `finally` after the loop. It sums the run's call tokens. Same UUID as its call rows.
- Cost file setup runs once, in `Log.__init__` via `_prepare_cost_csv()`. It creates the folder, writes the header if the file is missing or empty, and moves aside a file whose header differs from `COST_COLUMNS` (renamed to `running_cost_old_<timestamp>.csv`).
- `Log.cost(caller, session_id, values)` only appends one row. It never raises.
- `loop.py` is unchanged. Stub writes nothing.

### Decisions
- Anthropic `cost_usd`: blank. Filling it needs a per-model price table, which is not yet provided.
- Total row written in `finally`, so partial totals are kept if a run errors.
- Review findings 1 and 5 fixed (README, plan). Finding 6 applied: `time_stamps` renamed to `time_stamp`. Findings 2, 3 and 4 left as is.

### Status
- Built: `harness/log.py`, `harness/backends/agent_sdk.py`, `harness/backends/anthropic_sdk.py`, `README.md`.
- Verified: compiles; stub run passes with `.venv` Python 3.15; mocked anthropic run writes 2 call rows and 1 `anthropic_total` row with correct sums; `Log.cost` writes header and rows to a scratch file.
- Not run: real `agent-sdk` and `anthropic` calls (need a key or `claude login`).
- Review: the first review returned no `VERDICT:` line, so it was treated as FAIL. Fixes were applied as listed above. No new review run yet.
- Not committed. Commit notes need your confirmation first.
- Note: `main.py` prints `ANTHROPIC_API_KEY` in plain text. Pre-existing; not changed.
- Note: `main.py` uses nested same-quote f-strings, which need Python 3.12+. The system `python3` is 3.9.6; use `.venv/bin/python`.
