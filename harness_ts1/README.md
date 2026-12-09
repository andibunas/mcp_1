# harness_ts1

A small TypeScript agent loop with three interchangeable backends, selected by `--backend`. It is a port of `harness_py1`. The same tools, CLI flags, console format and cost CSV columns are used, so runs can be compared line by line.

| Backend | Command | Uses | Billing |
|---|---|---|---|
| `stub` (default) | `npm run stub -- --prompt "hello"` | Scripted fake model, no network | Free |
| `anthropic` | `npm start -- --backend anthropic --prompt "..."` | `@anthropic-ai/sdk`, Messages API. The harness runs the tool loop. | **Requires `ANTHROPIC_API_KEY`**, pay-per-token |
| `agent-sdk` | `npm start -- --backend agent-sdk --prompt "..."` | `@anthropic-ai/claude-agent-sdk`. The SDK runs the loop. | Either `ANTHROPIC_API_KEY` (pay-per-token) **or** `claude login` (Pro/Max plan) |

## Setup

Requires Node 20+.

```bash
cd harness_ts1
npm install
npm run build        # optional: type-check and compile to dist/
npm test             # vitest: tools, cost log, stub loop, mocked anthropic client
```

For `anthropic`:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."   # do not commit this
```

For `agent-sdk` on a plan: `claude login` once, and make sure `ANTHROPIC_API_KEY` is **unset**. If the key is set, the SDK uses it and bills per token. The harness logs `auth: ANTHROPIC_API_KEY is set -> API token billing` at startup.

## Options

- `--prompt TEXT` (required)
- `--backend {stub,anthropic,agent-sdk}` (default `stub`)
- `--max-turns N` (default 8). The stub needs at least 2.
- `--model NAME` (default for `anthropic`: `claude-haiku-5-5`; for `agent-sdk`, the SDK default)

Exit code: 0 when a final answer is printed, 1 when there is none or setup fails, 2 for bad arguments.

## Cost log (agent-sdk and anthropic)

Cost rows go to `logs/running_cost.csv` in this project (created on first run, with a header row). It is separate from `harness_py1`'s log. If the header ever differs from the expected columns, the old file is renamed to `running_cost_old_<timestamp>.csv`.

Rows are tagged by `caller`:
- `agent`: one row per `agent-sdk` run, from the SDK result. `cost_usd` is filled.
- `anthropic`: one row per Messages API call. `cost_usd` is blank because the API does not return a cost.
- `anthropic_total`: one summary row per `anthropic` run, written after its per-call rows. Its `caller` ends in `_total`, so filter those rows out before summing per-call rows.

`session_id` is the SDK session id for `agent`. For `anthropic` it is a UUID generated per run, shared by that run's call rows and its `anthropic_total` row.

Columns: `caller, session_id, time_stamp, cost_usd, input_tokens, output_tokens, thinking_tokens, cache_creation_input_tokens, cache_read_input_tokens, ephemeral_1h_input_tokens, fallback_credit, service_tier, speed`. Blank cells mean the SDK or API did not return that value. A logging failure prints `cost log not written: <reason>` and the run still returns its result.

## Tools

Shared by all backends, defined in `src/tools.ts`:
- `echo(text)`: returns the text. Useful for testing the loop.
- `read_file(path)`: reads a UTF-8 file inside the launch directory (returns the first 4000 chars).
- `list_dir(path)`: lists a directory inside the launch directory.

Paths are confined to the launch directory (symlinks are resolved first). The agent-sdk backend passes `tools: []`, so only these tools are available.

## Layout

```
src/main.ts              CLI: picks the backend
src/loop.ts              manual tool loop (stub + anthropic)
src/tools.ts             tool definitions and sandboxed executor
src/log.ts               console output, identical across backends; cost CSV writer
src/errors.ts            HarnessExit: fatal setup errors
src/backends/stub.ts
src/backends/anthropic.ts
src/backends/agent-sdk.ts
src/backends/index.ts    backend registry
test/                    vitest suites
logs/running_cost.csv    cost and token log (created on first run)
```

## Differences from harness_py1

- The API key is never printed. `harness_py1/main.py` prints it.
- Console dicts are printed as JSON (`{"text":"hi"}`), not Python repr (`{'text': 'hi'}`). Otherwise the lines match.
- The Agent SDK is loaded only when `agent-sdk` runs.
- Tool schemas are written twice: JSON Schema for the Messages API, zod shapes for the Agent SDK's MCP server.
- Behavior matches `harness_py1`, including its known issues from `review-output.md` (not applied): an empty tool-result message when `stop_reason` is `tool_use` with no tool blocks; an empty `end_turn` text returns `null`; no warning on `max_tokens`; no `disallowedTools` list.

## Pinned versions

From `package.json` / `package-lock.json`: `@anthropic-ai/sdk` 1.18.0, `@anthropic-ai/claude-agent-sdk` 0.3.337, `zod` 4.6.7, `typescript` 7.0.2, `tsx` 4.23.15, `vitest` 5.1.2.
