import { mkdtempSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { COST_COLUMNS, Log } from "../src/log.js";

function scratchCsv(): { csv: string; dir: string } {
  const dir = mkdtempSync(join(tmpdir(), "harness_ts1-log-"));
  return { csv: join(dir, "running_cost.csv"), dir };
}

describe("Log cost CSV", () => {
  beforeEach(() => {
    vi.spyOn(console, "log").mockImplementation(() => {});
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("writes the header on a new file and appends rows with blanks for missing fields", () => {
    const { csv } = scratchCsv();
    const log = new Log("test", csv);
    log.cost("anthropic", "sid-1", { input_tokens: 5, output_tokens: 2 });
    const lines = readFileSync(csv, "utf-8").trim().split("\n");
    expect(lines[0]).toBe(COST_COLUMNS.join(","));
    const fields = lines[1].split(",");
    expect(fields[0]).toBe("anthropic");
    expect(fields[1]).toBe("sid-1");
    expect(fields[3]).toBe(""); // cost_usd blank
    expect(fields[4]).toBe("5");
    expect(fields[5]).toBe("2");
  });

  it("moves aside a file whose header differs and starts a new one", () => {
    const { csv, dir } = scratchCsv();
    writeFileSync(csv, "old,header\nx,y\n");
    new Log("test", csv);
    const names = readdirSync(dir);
    expect(names.some((n) => n.startsWith("running_cost_old_"))).toBe(true);
    expect(readFileSync(csv, "utf-8").split("\n")[0]).toBe(COST_COLUMNS.join(","));
  });

  it("never throws when the row cannot be written", () => {
    // A regular file as the parent makes mkdir and append fail without touching real paths.
    const { dir } = scratchCsv();
    writeFileSync(join(dir, "blocker"), "x");
    const log = new Log("test", join(dir, "blocker", "running_cost.csv"));
    expect(() => log.cost("agent", "sid", { cost_usd: 0.1 })).not.toThrow();
  });
});
