/** Backend registry. Each module exposes run(prompt, maxTurns, model, log). */

import type { Log } from "../log.js";
import * as agentSdk from "./agent-sdk.js";
import * as anthropic from "./anthropic.js";
import * as stub from "./stub.js";

export type Backend = (
  prompt: string,
  maxTurns: number,
  model: string | undefined,
  log: Log,
) => Promise<string | null>;

export const BACKENDS: Record<string, Backend> = {
  stub: stub.run,
  anthropic: anthropic.run,
  "agent-sdk": agentSdk.run,
};
