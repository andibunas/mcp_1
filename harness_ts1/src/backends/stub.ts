/**
 * Stub backend: scripted model, no network, no cost.
 *
 * Turn 1 asks for the echo tool with the prompt as its input.
 * Turn 2 reports the tool result and stops.
 * Use it to check the loop and tools before spending any tokens.
 */

import type { Log } from "../log.js";
import { runManualLoop, type Block, type Message, type Step } from "../loop.js";

export async function run(prompt: string, maxTurns: number, _model: string | undefined, log: Log): Promise<string | null> {
  const step: Step = async (messages: Message[]) => {
    if (messages.length === 1) {
      // only the user prompt so far
      const block: Block = { type: "tool_use", id: "stub_1", name: "echo", input: { text: prompt } };
      return {
        content: [{ type: "text", text: "Calling echo." }, block],
        stopReason: "tool_use",
        usage: { input_tokens: 0, output_tokens: 0 },
      };
    }
    const last = messages[messages.length - 1].content as Block[];
    const lastResult = last[0].content;
    return {
      content: [{ type: "text", text: `Stub done. Tool returned: ${lastResult}` }],
      stopReason: "end_turn",
      usage: null,
    };
  };

  return runManualLoop(step, prompt, maxTurns, log);
}
