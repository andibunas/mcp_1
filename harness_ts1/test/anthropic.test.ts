import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Mock the SDK client so no network call or key is needed.
const create = vi.fn();
vi.mock("@anthropic-ai/sdk", () => {
  class APIError extends Error {}
  class AuthenticationError extends APIError {}
  class Anthropic {
    static APIError = APIError;
    static AuthenticationError = AuthenticationError;
    messages = { create };
  }
  return { default: Anthropic };
});

import { Log } from "../src/log.js";
import { run } from "../src/backends/anthropic.js";

describe("anthropic backend (mocked client)", () => {
  beforeEach(() => {
    process.env.ANTHROPIC_API_KEY = "test-key";
    vi.spyOn(console, "log").mockImplementation(() => {});
    create.mockReset();
  });

  afterEach(() => {
    delete process.env.ANTHROPIC_API_KEY;
    vi.restoreAllMocks();
  });

  const scratch = () => join(mkdtempSync(join(tmpdir(), "harness_ts1-ant-")), "running_cost.csv");

  it("fails fast without ANTHROPIC_API_KEY", async () => {
    delete process.env.ANTHROPIC_API_KEY;
    const log = new Log("anthropic", scratch());
    await expect(run("hi", 2, undefined, log)).rejects.toThrow(/ANTHROPIC_API_KEY/);
  });

  it("runs a tool turn then a final turn, writing per-call rows and one total row", async () => {
    create
      .mockResolvedValueOnce({
        content: [{ type: "tool_use", id: "t1", name: "echo", input: { text: "yo" } }],
        stop_reason: "tool_use",
        usage: { input_tokens: 10, output_tokens: 3 },
      })
      .mockResolvedValueOnce({
        content: [{ type: "text", text: "done" }],
        stop_reason: "end_turn",
        usage: { input_tokens: 20, output_tokens: 4 },
      });

    const log = new Log("anthropic", scratch());
    const writes: Array<[string, string, Record<string, unknown>]> = [];
    vi.spyOn(log, "cost").mockImplementation((caller, sid, values) => {
      writes.push([caller, sid, values]);
    });

    const result = await run("hi", 8, undefined, log);
    expect(result).toBe("done");
    expect(create).toHaveBeenCalledTimes(2);
    expect(create.mock.calls[0][0].model).toBe("claude-haiku-5-5");

    const callers = writes.map((w) => w[0]);
    expect(callers).toEqual(["anthropic", "anthropic", "anthropic_total"]);
    const total = writes[2][2];
    expect(total.input_tokens).toBe(30);
    expect(total.output_tokens).toBe(7);
    expect(new Set(writes.map((w) => w[1])).size).toBe(1);
  });
});
