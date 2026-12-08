# harness_py1

A small Python agent loop with three interchangeable backends, selected by `--backend`. The same tools and the same log format are used for each, so you can compare them directly.

| Backend | Command | Uses | Billing |
|---|---|---|---|
| `stub` (default) | `python main.py --backend stub --prompt "hello"` | Scripted fake model, no network | Free |
| `anthropic` | `python main.py --backend anthropic --prompt "..."` | Anthropic Python SDK, Messages API. The harness runs the tool loop. | **Requires `ANTHROPIC_API_KEY`**, pay-per-token |
| `agent-sdk` | `python main.py --backend agent-sdk --prompt "..."` | Claude Agent SDK. The SDK runs the loop. | Either `ANTHROPIC_API_KEY` (pay-per-token) **or** `claude login` (Pro/Max plan) |

## Which backend needs what

- **stub**: nothing. Use it first to check the loop and tools.
- **anthropic**: only this one *must* have an API key. It will not run without `ANTHROPIC_API_KEY`. Create a key in the Claude Console. Every call is billed at API token rates, separately from any Claude.ai or Pro subscription.
- **agent-sdk**: does not strictly need an API key.
  - If `ANTHROPIC_API_KEY` is set, the SDK uses it and bills per token. The harness prints `auth: ANTHROPIC_API_KEY is set -> API token billing` at startup.
  - If it is not set, the SDK uses your `claude login` session (Pro/Max). Usage counts against the plan's Agent SDK credit. Anthropic's pages describe this credit and a planned billing change; check the current rules at https://code.claude.com/docs/en/authentication before relying on it.
  - An exported `ANTHROPIC_API_KEY` overrides the login, so you can be billed without noticing. Unset it to use the plan.
  - The SDK requires **Python 3.10+** and bundles the Claude Code CLI.

Short answer: only `anthropic` requires an API key. `agent-sdk` can run on a plan login, but the key takes priority if it is set.

## Setup

```bash
cd harness_py1
python3.12 -m venv .venv           # use 3.10+ for agent-sdk; 3.9 is enough for stub/anthropic
source .venv/bin/activate
pip install -r requirements.txt
```

For `anthropic`:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."   # do not commit this
```

For `agent-sdk` on a plan: `claude login` once, and make sure `ANTHROPIC_API_KEY` is **unset**.

## Options

- `--prompt TEXT` (required)
- `--backend {stub,anthropic,agent-sdk}` (default `stub`)
- `--max-turns N` (default 8)
- `--model NAME` (defaults: `claude-sonnet-5-5` for anthropic; the SDK's default for agent-sdk)

## Cost log (agent-sdk and anthropic)

Cost rows go to `logs/running_cost.csv` (created on first run, with a header row). All writes go through `Log.cost()` in `harness/log.py`, which appends with Python file I/O.

Rows are tagged by `caller`:
- `agent`: one row per `agent-sdk` run, from the SDK result. `cost_usd` is filled.
- `anthropic`: one row per Messages API call in the `anthropic` backend. `cost_usd` is blank because the API does not return a cost.
- `anthropic_total`: one summary row per `anthropic` run, written after its per-call rows. It sums the token columns of that run's calls. Its `caller` ends in `_total`, so filter those rows out before summing per-call rows.

`session_id` is the SDK session id for `agent`. For `anthropic` it is a UUID generated per run, shared by that run's call rows and its `anthropic_total` row.

| Column | Source |
|---|---|
| `caller` | `agent`, `anthropic`, or `anthropic_total` (see above) |
| `session_id` | SDK session id (`agent`), or per-run UUID (`anthropic`, `anthropic_total`) |
| `time_stamp` | Local time when the row was written, ISO 8601 |
| `cost_usd` | `total_cost_usd` from the SDK result (`agent` only) |
| `input_tokens` | `usage.input_tokens` |
| `output_tokens` | `usage.output_tokens` |
| `thinking_tokens` | `usage.output_tokens_details.thinking_tokens` |
| `cache_creation_input_tokens` | `usage.cache_creation_input_tokens` |
| `cache_read_input_tokens` | `usage.cache_read_input_tokens` |
| `ephemeral_1h_input_tokens` | `usage.cache_creation.ephemeral_1h_input_tokens` |
| `fallback_credit` | `usage.fallback_credit` |

Blank cells mean the SDK or API did not return that value. If a row cannot be written, the harness prints `cost log not written: <reason>` and the run still returns its result. `cost_usd` is the cost of that run only, not a running total. Sum the `agent` rows to get the total.

## Tools

Shared by all backends, defined in `harness/tools.py`:
- `echo(text)`: returns the text. Useful for testing the loop.
- `read_file(path)`: reads a UTF-8 file inside the launch directory (first 4000 chars).
- `list_dir(path)`: lists a directory inside the launch directory.

Paths are confined to the launch directory. The agent-sdk backend disables all built-in Claude Code tools, so only these are available.

## Layout

```
main.py                    CLI: picks the backend
harness/loop.py            manual tool loop (stub + anthropic)
harness/tools.py           tool definitions and sandboxed executor
harness/log.py            console output, identical across backends
logs/running_cost.csv      cost and token log for agent and anthropic runs (created on first run)
harness/backends/stub.py
harness/backends/anthropic_sdk.py
harness/backends/agent_sdk.py
```

## Verify without spending tokens

```bash
python main.py --backend stub --prompt "echo hello"
```

Expected: a `tool_call` for `echo`, a `tool_result`, and a final line `Stub done. Tool returned: echo hello`.

Missing-key check:
```bash
env -u ANTHROPIC_API_KEY python main.py --backend anthropic --prompt hi   # exits 1 with a clear message
```
