import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Log } from "../src/log.js";
import { run as runStub } from "../src/backends/stub.js";

describe("stub backend", () => {
  let lines: string[];

  beforeEach(() => {
    lines = [];
    vi.spyOn(console, "log").mockImplementation((...a: unknown[]) => {
      lines.push(a.join(" "));
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  const scratch = () => join(mkdtempSync(join(tmpdir(), "harness_ts1-loop-")), "running_cost.csv");

  it("runs echo and reports the result in two turns", async () => {
    const log = new Log("stub", scratch());
    const result = await runStub("echo hello", 8, undefined, log);
    expect(result).toBe("Stub done. Tool returned: echo hello");
    expect(lines.some((l) => l.includes("[tool_call] echo"))).toBe(true);
    expect(lines.some((l) => l.includes("[tool_result] echo: echo hello"))).toBe(true);
  });

  it("returns null when --max-turns is 1 (stub needs 2)", async () => {
    const log = new Log("stub", scratch());
    const result = await runStub("hi", 1, undefined, log);
    expect(result).toBeNull();
    expect(lines.some((l) => l.includes("stopped: reached --max-turns=1"))).toBe(true);
  });
});
