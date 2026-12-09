/**
 * Anthropic SDK backend: Messages API, harness-owned tool loop.
 *
 * Auth: ANTHROPIC_API_KEY (Console API key). Billed per token at API rates.
 */

import { randomUUID } from "node:crypto";
import Anthropic from "@anthropic-ai/sdk";
import * as tools from "../tools.js";
import { HarnessExit } from "../errors.js";
import type { Log } from "../log.js";
import { runManualLoop, type Block, type Message, type Step } from "../loop.js";

export const DEFAULT_MODEL = "claude-haiku-5-5";

const TOTAL_KEYS = [
  "input_tokens",
  "output_tokens",
  "thinking_tokens",
  "cache_creation_input_tokens",
  "cache_read_input_tokens",
  "ephemeral_1h_input_tokens",
] as const;

type Loose = Record<string, any>;

function logDebug(log: Log, resp: unknown): void {
  // Dump the raw response for debugging. Never throws, so it cannot abort a run.
  try {
    log.info(`Anthropic response: ${JSON.stringify(resp)}`);
    log.info(`Anthropic response json: ${JSON.stringify(resp, null, 2)}`);
  } catch (exc) {
    try {
      log.info(`Anthropic response log not written: ${(exc as Error).message}`);
    } catch {
      /* ignore */
    }
  }
}

/** Map one API response's usage to the CSV fields. Fields the API does not report stay undefined. */
function usageValues(usage: Loose): Record<string, unknown> {
  // thinking tokens are a breakdown of output_tokens, not an addition to it.
  return {
    input_tokens: usage.input_tokens,
    output_tokens: usage.output_tokens,
    thinking_tokens: usage.output_tokens_details?.thinking_tokens,
    cache_creation_input_tokens: usage.cache_creation_input_tokens,
    cache_read_input_tokens: usage.cache_read_input_tokens,
    ephemeral_1h_input_tokens: usage.cache_creation?.ephemeral_1h_input_tokens,
    service_tier: usage.service_tier,
    speed: usage.speed,
  };
}

function newTotals(): Record<(typeof TOTAL_KEYS)[number], number> {
  return {
    input_tokens: 0,
    output_tokens: 0,
    thinking_tokens: 0,
    cache_creation_input_tokens: 0,
    cache_read_input_tokens: 0,
    ephemeral_1h_input_tokens: 0,
  };
}

function addTotals(totals: Record<string, number>, values: Record<string, unknown>): void {
  for (const key of TOTAL_KEYS) {
    const v = values[key];
    // Only plain integers are summed; anything else is skipped so the total never throws.
    if (typeof v === "number" && Number.isInteger(v)) totals[key] += v;
  }
}

export async function run(prompt: string, maxTurns: number, model: string | undefined, log: Log): Promise<string | null> {
  if (!process.env.ANTHROPIC_API_KEY) {
    throw new HarnessExit(
      "anthropic backend needs ANTHROPIC_API_KEY set (Claude Console API key). See README.md.",
    );
  }

  const client = new Anthropic();
  const chosen = model ?? DEFAULT_MODEL;
  const specs = tools.anthropicSpecs() as unknown as Anthropic.Tool[];
  const sessionId = randomUUID();
  const totals = newTotals();
  let calls = 0;

  const step: Step = async (messages: Message[]) => {
    let resp: Anthropic.Message;
    try {
      resp = await client.messages.create({
        model: chosen,
        max_tokens: 1024,
        tools: specs,
        messages: messages as unknown as Anthropic.MessageParam[],
      });
      logDebug(log, resp);
    } catch (exc) {
      if (exc instanceof Anthropic.AuthenticationError) {
        console.log(`Anthropic AuthenticationError: ${exc.message}`);
        return { content: [], stopReason: "error", usage: null };
      }
      if (exc instanceof Anthropic.APIError) {
        console.log(`Anthropic APIError: ${exc.message}`);
      }
      throw exc;
    }

    const usage = { input_tokens: resp.usage.input_tokens, output_tokens: resp.usage.output_tokens };
    // One row per API call. The Messages API reports no cost, so cost_usd stays blank.
    const values = usageValues(resp.usage as unknown as Loose);
    log.cost("anthropic", sessionId, values);
    calls += 1;
    addTotals(totals, values);
    // Plain JSON copy: drops undefined fields, as exclude_none did in Python.
    const content = JSON.parse(JSON.stringify(resp.content)) as Block[];
    return { content, stopReason: resp.stop_reason, usage };
  };

  try {
    return await runManualLoop(step, prompt, maxTurns, log);
  } finally {
    // One summary row per run, after all calls; caller suffixed "_total".
    if (calls > 0) log.cost("anthropic_total", sessionId, totals);
  }
}
