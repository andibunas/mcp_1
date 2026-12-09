/**
 * Run one prompt through a chosen backend.
 *
 *   npm run stub -- --prompt "hello"                        # no network, no cost
 *   npm start -- --backend anthropic --prompt "..."         # needs ANTHROPIC_API_KEY
 *   npm start -- --backend agent-sdk --prompt "..."         # API key or `claude login`
 */

import { parseArgs } from "node:util";
import { BACKENDS } from "./backends/index.js";
import { HarnessExit } from "./errors.js";
import { Log } from "./log.js";

async function main(argv: string[]): Promise<number> {
  let values: ReturnType<typeof parseArgs<{ options: typeof OPTIONS }>>["values"];
  try {
    ({ values } = parseArgs({ args: argv, strict: true, options: OPTIONS }));
  } catch (exc) {
    console.error(`error: ${(exc as Error).message}`);
    return 2;
  }

  if (values.prompt === undefined) {
    console.error("error: --prompt is required");
    return 2;
  }
  const backend = values.backend ?? "stub";
  if (!Object.hasOwn(BACKENDS, backend)) {
    console.error(`error: --backend must be one of: ${Object.keys(BACKENDS).sort().join(", ")}`);
    return 2;
  }
  const rawTurns = values["max-turns"] ?? "8";
  if (!/^-?\d+$/.test(rawTurns)) {
    console.error("error: --max-turns must be an integer");
    return 2;
  }
  const maxTurns = Number(rawTurns);

  const log = new Log(backend);
  const result = await BACKENDS[backend](values.prompt, maxTurns, values.model, log);
  log.final(result);
  return result !== null ? 0 : 1;
}

const OPTIONS = {
  backend: { type: "string", default: "stub" },
  prompt: { type: "string" },
  "max-turns": { type: "string", default: "8" },
  model: { type: "string" },
} as const;

// log process.argv
console.log(`process.argv: ${JSON.stringify(process.argv)}`);

main(process.argv.slice(2))
  .then((code) => {
    process.exitCode = code;
  })
  .catch((err: unknown) => {
    if (err instanceof HarnessExit) {
      console.error(err.message);
    } else {
      console.error(err);
    }
    process.exitCode = 1;
  });
