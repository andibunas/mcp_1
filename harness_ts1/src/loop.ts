/**
 * Manual agent loop, shared by the stub and anthropic backends.
 *
 * The harness owns the loop: call the model, run any tool_use blocks, feed
 * tool_result blocks back, repeat until the model stops asking for tools or
 * maxTurns is reached.
 *
 * A backend supplies a Step. The agent-sdk backend does not use this loop;
 * the SDK runs its own.
 */

import * as tools from "./tools.js";
import type { Log } from "./log.js";

export type Block = Record<string, any>;

export interface Message {
  role: "user" | "assistant";
  content: string | Block[];
}

export interface StepResult {
  content: Block[];
  stopReason: string | null;
  usage: unknown;
}

export type Step = (messages: Message[]) => Promise<StepResult>;

export async function runManualLoop(
  step: Step,
  prompt: string,
  maxTurns: number,
  log: Log,
): Promise<string | null> {
  const messages: Message[] = [{ role: "user", content: prompt }];

  for (let turn = 1; turn <= maxTurns; turn++) {
    log.turn(turn);
    const { content, stopReason, usage } = await step(messages);
    log.usage(usage);
    messages.push({ role: "assistant", content });

    for (const block of content) {
      if (block.type === "text" && block.text) log.assistantText(block.text);
    }

    if (stopReason !== "tool_use") {
      const text = content
        .filter((b) => b.type === "text")
        .map((b) => b.text ?? "")
        .join("");
      return text || null;
    }

    const results: Block[] = [];
    for (const block of content) {
      if (block.type !== "tool_use") continue;
      log.toolCall(block.name, block.input);
      const [output, isError] = tools.execute(block.name, block.input);
      log.toolResult(block.name, output, isError);
      results.push({
        type: "tool_result",
        tool_use_id: block.id,
        content: output,
        is_error: isError,
      });
    }
    messages.push({ role: "user", content: results });
  }

  log.info(`stopped: reached --max-turns=${maxTurns}`);
  return null;
}
