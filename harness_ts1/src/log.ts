/** Uniform console output so the three backends can be compared line by line. */

import { appendFileSync, closeSync, existsSync, mkdirSync, openSync, readSync, renameSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const GREEN = "\x1b[32m";
const RESET = "\x1b[0m";

// src/log.ts (or dist/log.js) -> one level up is the project root (harness_ts1/)
const PROJECT_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
export const COST_CSV = join(PROJECT_ROOT, "logs", "running_cost.csv");

export const COST_COLUMNS = [
  "caller",
  "session_id",
  "time_stamp",
  "cost_usd",
  "input_tokens",
  "output_tokens",
  "thinking_tokens",
  "cache_creation_input_tokens",
  "cache_read_input_tokens",
  "ephemeral_1h_input_tokens",
  "fallback_credit",
  "service_tier",
  "speed",
];

function csvLine(fields: string[]): string {
  return (
    fields.map((f) => (/[",\r\n]/.test(f) ? `"${f.replace(/"/g, '""')}"` : f)).join(",") + "\n"
  );
}

/** Read only the first line of a file (the header), without loading the whole file. */
function readFirstLine(path: string): string {
  const fd = openSync(path, "r");
  try {
    const buf = Buffer.alloc(4096);
    const n = readSync(fd, buf, 0, buf.length, 0);
    return buf.subarray(0, n).toString("utf-8").split(/\r?\n/)[0];
  } finally {
    closeSync(fd);
  }
}

/** ISO 8601 local time with offset, seconds precision (matches Python isoformat(timespec="seconds")). */
function isoLocal(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  const off = -d.getTimezoneOffset();
  const sign = off >= 0 ? "+" : "-";
  const a = Math.abs(off);
  return (
    `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T` +
    `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}` +
    `${sign}${p(Math.floor(a / 60))}:${p(a % 60)}`
  );
}

function localStamp(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return (
    `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-` +
    `${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
  );
}

export class Log {
  readonly backend: string;
  readonly costCsv: string;

  /** costCsv defaults to logs/running_cost.csv; tests pass a scratch path. */
  constructor(backend: string, costCsv: string = COST_CSV) {
    this.backend = backend;
    this.costCsv = costCsv;
    console.log(`${GREEN}================================`);
    console.log(`*****   backend: ${backend}   `);
    console.log(`================================${RESET}`);
    // One-time setup: runs here, not on every cost() call.
    this.prepareCostCsv();
  }

  /**
   * Locate the cost CSV, move aside a file with an old header, and write the header
   * if the file is new or empty. Runs once from the constructor. Never throws.
   */
  private prepareCostCsv(): void {
    try {
      mkdirSync(dirname(this.costCsv), { recursive: true });
      if (existsSync(this.costCsv) && statSync(this.costCsv).size > 0) {
        const existing = readFirstLine(this.costCsv).split(",");
        if (existing.join(",") !== COST_COLUMNS.join(",")) {
          // Old schema: move it aside so rows never sit under the wrong header.
          const stamp = localStamp(new Date());
          const ext = extname(this.costCsv);
          const stem = basename(this.costCsv, ext);
          const archived = join(dirname(this.costCsv), `${stem}_old_${stamp}${ext}`);
          renameSync(this.costCsv, archived);
          this.info(`cost log header changed; old file moved to ${basename(archived)}`);
        }
      }
      if (!existsSync(this.costCsv) || statSync(this.costCsv).size === 0) {
        writeFileSync(this.costCsv, csvLine(COST_COLUMNS), "utf-8");
      }
    } catch (exc) {
      // a logging failure must not abort the run
      this.safeInfo(`cost log setup failed: ${(exc as Error).message}`);
    }
  }

  /** Append one row to the cost CSV. Missing fields stay blank. Never throws. */
  cost(caller: string, sessionId: string, values: Record<string, unknown>): void {
    try {
      const row: Record<string, unknown> = {
        caller,
        session_id: sessionId,
        time_stamp: isoLocal(new Date()),
        ...values,
      };
      const fields = COST_COLUMNS.map((c) => (row[c] === null || row[c] === undefined ? "" : String(row[c])));
      appendFileSync(this.costCsv, csvLine(fields), "utf-8");
    } catch (exc) {
      // a logging failure must not abort the run
      this.safeInfo(`cost log not written: ${(exc as Error).message}`);
    }
  }

  private safeInfo(msg: string): void {
    try {
      this.info(msg);
    } catch {
      /* ignore */
    }
  }

  turn(n: number): void {
    console.log(`--- turn ${n} ---`);
  }

  assistantText(text: string): void {
    console.log(`[assistant] ${text}`);
  }

  toolCall(name: string, args: unknown): void {
    console.log(`[tool_call] ${name} ${JSON.stringify(args)}`);
  }

  toolResult(name: string, output: string, isError: boolean): void {
    const tag = isError ? "tool_error" : "tool_result";
    console.log(`[${tag}] ${name}: ${output}`);
  }

  usage(usage: unknown): void {
    if (usage !== null && usage !== undefined) {
      console.log(`[usage] ${JSON.stringify(usage)}`);
    }
  }

  info(msg: string): void {
    console.log(`[info] ${msg}`);
  }

  final(text: string | null): void {
    console.log(`=== final ===\n${text ?? "(no final answer)"}`);
  }
}
