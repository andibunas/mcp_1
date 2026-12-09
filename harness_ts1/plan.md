# harness_ts1 plan

## Context
A TypeScript twin of `harness_py1`: one agent loop with a `--backend` flag (`stub`, `anthropic`, `agent-sdk`). Same tools, same CLI flags, same console output format, and same cost CSV schema, so the Python and TypeScript runs can be compared line by line. Implemented; see Status.

## Layout
Sibling of `harness_py1` under `mcp_1/`.

```
harness_ts1/
  plan.md                  this file
  README.md                backends, auth, cost log, tools (mirrors harness_py1 README)
  package.json             scripts: build, start, stub, test
  tsconfig.json            strict, NodeNext modules, target ES2022
  .gitignore               node_modules/, dist/, logs/, .env
  src/
    main.ts                CLI: parses --backend, --prompt, --max-turns, --model
    log.ts                 console output + cost CSV (same columns as harness_py1)
    loop.ts                manual tool loop (stub + anthropic)
    tools.ts               echo, read_file, list_dir; sandboxed to launch directory
    backends/
      index.ts             registry: stub, anthropic, agent-sdk
      stub.ts              scripted model, no network, no cost
      anthropic.ts         @anthropic-ai/sdk, Messages API; needs ANTHROPIC_API_KEY
      agent-sdk.ts         @anthropic-ai/claude-agent-sdk; SDK runs the loop
  test/
    tools.test.ts          sandbox escape, missing args, truncation
    log.test.ts            header create, header migration, row append never throws
    loop.test.ts           stub path end to end
    anthropic.test.ts      mocked client: per-call rows + *_total row
  logs/running_cost.csv    created on first run (gitignored)
```

## Design

### Shared
- **Tools** (`tools.ts`): same three tools and same JSON schemas as `harness_py1/harness/tools.py`. Paths resolved against `process.cwd()` at startup and rejected if they escape it (`path.relative` check, not string prefix). `read_file` reads the whole file and then truncates to 4000 chars, as in `harness_py1`. `execute()` reports a missing argument as `missing argument: <name>`, as the Python KeyError did. Never throws.
- **Loop** (`loop.ts`): same algorithm as `loop.py`. If `stop_reason` is `tool_use` but no `tool_use` blocks come back, it logs the empty tool-result message is sent as in `harness_py1`. An empty `end_turn` text returns `null`, as in `harness_py1`.
- **Log** (`log.ts`): console output identical to `log.py`. Cost CSV setup runs once in the constructor. If the header differs from the expected columns, the old file is renamed to `running_cost_old_<stamp>.csv`. `cost()` appends one row and never throws. Same 13 columns as `COST_COLUMNS`, same `caller` values (`agent`, `anthropic`, `anthropic_total`).
- **CLI** (`main.ts`): same flags and defaults (`--backend stub`, `--max-turns 8`, `--model` optional). Exit 0 when a final answer exists, 1 otherwise.

### Backends
- **stub**: turn 1 calls `echo` with the prompt. Turn 2 reports the result. Needs `--max-turns` of at least 2.
- **anthropic**: `client.messages.create` per turn. Fails fast with a clear message if `ANTHROPIC_API_KEY` is missing. Catches `Anthropic.AuthenticationError` and returns no content, as in `harness_py1`. Other API errors print one line and are re-raised, so the process exits with a stack trace as in `harness_py1`. No warning on `max_tokens`. One `anthropic` row per call, and one `anthropic_total` row in a `finally`, with the same session UUID (`crypto.randomUUID()`).
- **agent-sdk**: `query({ prompt, options })` from `@anthropic-ai/claude-agent-sdk`. Harness tools go in an in-process MCP server built with the SDK's tool helper. Built-ins are disabled with `tools: []` only, as in `harness_py1`. The `allowedTools` list contains only `mcp__harness__<name>`. Auth is left to the SDK, the same as in Python: `ANTHROPIC_API_KEY` if set, otherwise `claude login`. Logs the auth mode at startup. `result` message → `agent` cost row.

## Differences from harness_py1
- **Do not print the API key.** `main.py` in harness_py1 prints `ANTHROPIC_API_KEY` in plain text, and `anthropic_sdk.py` dumps full responses at info level. harness_ts1 logs only whether the key is set. Full response dumps go behind a `HARNESS_DEBUG=1` env var.
- No import-time `print` side effects in `main.ts`.
- Node has no `from __future__` or Python-version gate, so drop the Python 3.10+ checks. The Node version check is `engines.node >= 20`.
- Tool sandbox uses `path.relative`, not a string prefix check.

## Dependencies
- Runtime: `@anthropic-ai/sdk` and `@anthropic-ai/claude-agent-sdk`. Latest on npm at planning time (`npm view`): `@anthropic-ai/sdk` 1.18.0, `@anthropic-ai/claude-agent-sdk` 0.3.337. Pin the versions installed at implementation time and record them in the README.
- Dev: `typescript`, `tsx` (run TS directly), `vitest` (tests), `@types/node`.
- Node 22.19.0 is installed here. Target Node 20+.
- `zod` is used only for the Agent SDK tool shapes. The Messages API schemas are plain JSON Schema objects, as in Python.

## Auth and cost
Same table as harness_py1:

| Backend | Needs an API key? | Billing |
|---|---|---|
| stub | No | Free |
| anthropic | **Yes** | Per token at API rates |
| agent-sdk | No (optional) | Key set: per token. No key: `claude login` plan credit. |

## Verification (before the review step)
1. `npm run build` passes under `strict`.
2. `npm test` passes (sandbox, log, loop, mocked anthropic).
3. `npm run stub -- --prompt "echo hello"` shows an `echo` tool call, its result, and `Stub done. Tool returned: echo hello`.
4. `env -u ANTHROPIC_API_KEY npx tsx src/main.ts --backend anthropic --prompt hi` exits 1 with a clear message.
5. Compare with harness_py1 on the stub: identical console lines.
6. Real `anthropic` and `agent-sdk` calls: only after the user confirms they want them run (they cost money or use plan credit).

## Status (implemented)
- Built: all files in the layout, plus `src/errors.ts`, `src/backends/index.ts`, and `test/*.test.ts`.
- Decisions applied: default model `claude-haiku-5-5`; own cost CSV in `harness_ts1/logs/`; review-output.md fixes NOT applied (port as-is, per user).
- Scope: port as-is to `harness_py1` behavior (user decision, review round 2). Deviations kept: the API key is never printed; zod shapes for the Agent SDK tool shapes (its TS `tool()` requires it); the Agent SDK is loaded lazily; `--backend` and bad arguments exit 2 (argparse behavior).
- Verified: `tsc` strict passes; `npm test` 13/13 passes; `npm run build` works; stub run and missing-key path behave as specified; bad `--backend` exits 2.
- Not run: real `anthropic` and `agent-sdk` calls (need a key or `claude login`).
- Review round 1: FAIL (3 Medium, 7 Low). User chose to fix all 10. Applied: backend lookup uses Object.hasOwn; bad arguments exit 2; Log takes the CSV path as a parameter so tests never touch logs/; missing SDK package gives HarnessExit; --max-turns must match an integer pattern; cost CSV header read from the first line only; truncation test asserts exact output; README lists pinned versions. Reverted in round 2: HARNESS_DEBUG gate, one-line API error conversion.
- Review round 2: FAIL (2 Medium, 8 Low). User chose "Revert to 'port as is'". Reverted the HARNESS_DEBUG gate and the API error conversion to match harness_py1. Docs corrected (read_file, review-item claims). Stale "No zod" removed. Test hygiene fixed: never-throws test uses a blocker file; tmp-fixtures/ is git-ignored. Not changed (matching harness_py1 or out of port-as-is scope): --max-turns 0/negative accepted; import errors reported as missing; symlink fallback; UTF-16 counting; test coverage gaps.
- Not committed. Commit notes need user confirmation first.

## Steps (done, in this order)
1. Scaffold: `package.json`, `tsconfig.json`, `.gitignore`, install deps.
2. `tools.ts` + `log.ts` + tests.
3. `loop.ts` + `stub.ts` + `main.ts`. Run step 3 of Verification.
4. `anthropic.ts` + mocked test.
5. `agent-sdk.ts`. Compile-check only until the user approves a real run.
6. `README.md`.
7. Run `implement-with-review` on the changed files. Report the verdict. Ask before changing code for any FAIL.
8. Commit only after the user confirms the commit notes (CLAUDE.md rule).

## Open questions
1. Default Anthropic model: `harness_py1` code uses `claude-haiku-5-5`, its README says `claude-sonnet-5-5`. Recommend `claude-haiku-5-5` (matches the code), with `--model` to override.
2. Cost log: separate `harness_ts1/logs/running_cost.csv` (recommended, so Python and TS rows do not mix), or share the Python file?
3. Scope: answered in round 2: port as-is (see Status).
4. Git: keep harness_ts1 in the existing `mcp_1` repo (recommended), and commit only after you confirm the notes?
