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
