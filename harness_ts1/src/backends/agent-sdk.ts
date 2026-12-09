/**
 * Claude Agent SDK backend: the SDK runs the agent loop, the harness logs it.
 *
 * The SDK bundles the Claude Code CLI, which it launches as a subprocess.
 *
 * Auth (checked by the SDK, not by this file):
 *   - ANTHROPIC_API_KEY set  -> billed per token at API rates. It overrides
 *     any claude login.
 *   - otherwise              -> uses your `claude login` (Pro/Max plan).
 */

import * as tools from "../tools.js";
import { HarnessExit } from "../errors.js";
import type { Log } from "../log.js";

const SERVER_NAME = "harness";

type Loose = Record<string, any>;
type Sdk = typeof import("@anthropic-ai/claude-agent-sdk");

function costValues(msg: Loose): Record<string, unknown> {
  // Fields the SDK does not report stay undefined (blank in the CSV).
  const usage: Loose = msg.usage ?? {};
  return {
    cost_usd: msg.total_cost_usd,
    input_tokens: usage.input_tokens,
    output_tokens: usage.output_tokens,
    thinking_tokens: usage.output_tokens_details?.thinking_tokens,
    cache_creation_input_tokens: usage.cache_creation_input_tokens,
    cache_read_input_tokens: usage.cache_read_input_tokens,
    ephemeral_1h_input_tokens: usage.cache_creation?.ephemeral_1h_input_tokens,
    fallback_credit: usage.fallback_credit,
  };
}

function logAuth(log: Log): void {
  if (process.env.ANTHROPIC_API_KEY) {
    log.info("auth: ANTHROPIC_API_KEY is set -> API token billing");
  } else {
    log.info("auth: no ANTHROPIC_API_KEY -> using `claude login` (plan credit)");
  }
}

function logAssistant(log: Log, msg: Loose, turn: number): void {
  log.turn(turn);
  for (const block of msg.message.content as Loose[]) {
    if (block.type === "text") log.assistantText(block.text);
    else if (block.type === "tool_use") log.toolCall(block.name, block.input);
  }
}

function logResult(log: Log, msg: Loose): void {
  log.usage({ cost_usd: msg.total_cost_usd, usage: msg.usage, stop: msg.stop_reason });
  log.cost("agent", msg.session_id, costValues(msg));
  if (msg.is_error) log.info(`error: ${msg.subtype} ${msg.errors ?? ""}`);
}

async function loadSdk(): Promise<Sdk> {
  // Loaded here, not at import, so the stub and anthropic backends never load the SDK.
  try {
    return await import("@anthropic-ai/claude-agent-sdk");
  } catch {
    throw new HarnessExit("claude-agent-sdk missing: run `npm install` in harness_ts1.");
  }
}

export async function run(prompt: string, maxTurns: number, model: string | undefined, log: Log): Promise<string | null> {
  const sdk = await loadSdk();
  logAuth(log);

  const mcpTools = tools.TOOLS.map((t) =>
    sdk.tool(t.name, t.description, t.zodShape, async (args) => {
      const [output, isError] = tools.execute(t.name, args as Record<string, unknown>);
      return { content: [{ type: "text" as const, text: output }], isError };
    }),
  );
  const server = sdk.createSdkMcpServer({ name: SERVER_NAME, tools: mcpTools });

  const options = {
    tools: [] as string[], // disable all built-in Claude Code tools; only harness tools
    mcpServers: { [SERVER_NAME]: server },
    allowedTools: tools.TOOLS.map((t) => `mcp__${SERVER_NAME}__${t.name}`),
    maxTurns,
    model,
  };

  let final: string | null = null;
  let turn = 0;
  for await (const raw of sdk.query({ prompt, options })) {
    const msg = raw as Loose;
    if (msg.type === "assistant") {
      turn += 1;
      logAssistant(log, msg, turn);
    } else if (msg.type === "result") {
      logResult(log, msg);
      final = msg.result ?? null;
    }
  }
  return final;
}
