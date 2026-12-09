import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { execute } from "../src/tools.js";

// The workspace is process.cwd() (harness_ts1/ under npm test), so fixtures go under it.
const FIXTURE_DIR = join(process.cwd(), "tmp-fixtures");
const LONG_FILE = "tmp-fixtures/long.txt";

describe("tools.execute", () => {
  beforeAll(() => {
    mkdirSync(FIXTURE_DIR, { recursive: true });
    writeFileSync(join(FIXTURE_DIR, "long.txt"), "a".repeat(5000), "utf-8");
  });

  afterAll(() => {
    rmSync(FIXTURE_DIR, { recursive: true, force: true });
  });

  it("echo returns the text", () => {
    expect(execute("echo", { text: "hi" })).toEqual(["hi", false]);
  });

  it("reports a missing required argument", () => {
    expect(execute("echo", {})).toEqual(["missing argument: text", true]);
  });

  it("reports an unknown tool", () => {
    expect(execute("nope", {})).toEqual(["unknown tool: nope", true]);
  });

  it("list_dir lists the workspace by default", () => {
    const [out, isError] = execute("list_dir", {});
    expect(isError).toBe(false);
    expect(out.length).toBeGreaterThan(0);
  });

  it("rejects paths that escape the workspace", () => {
    const [out, isError] = execute("read_file", { path: "../../../../etc/hosts" });
    expect(isError).toBe(true);
    expect(out).toMatch(/path escapes workspace|ENOENT/);
  });

  it("read_file truncates files longer than 4000 chars to exactly 4000 plus the marker", () => {
    const [out, isError] = execute("read_file", { path: LONG_FILE });
    expect(isError).toBe(false);
    expect(out).toBe("a".repeat(4000) + "\n...[truncated]");
  });
});
