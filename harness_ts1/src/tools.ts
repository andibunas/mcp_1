/**
 * Shared tool registry used by every backend.
 *
 * Each tool is defined once here. The Anthropic backend sends the JSON schemas
 * to the Messages API; the Agent SDK backend wraps the same functions as an
 * in-process MCP server (using the zod shapes). Tools are sandboxed to
 * WORKSPACE (the directory the harness was launched from).
 */

import { readdirSync, readFileSync, realpathSync } from "node:fs";
import { isAbsolute, relative, resolve, sep } from "node:path";
import { z } from "zod";

function realOrResolved(p: string): string {
  try {
    return realpathSync(p);
  } catch {
    return resolve(p);
  }
}

const WORKSPACE = realOrResolved(process.cwd());
console.log(`WORKSPACE: ${WORKSPACE}`);
console.log(`process.cwd(): ${process.cwd()}`);

export interface Tool {
  name: string;
  description: string;
  /** JSON Schema sent to the Messages API. */
  inputSchema: Record<string, unknown>;
  /** Same arguments as zod, used by the Agent SDK MCP server. */
  zodShape: z.ZodRawShape;
  fn: (args: Record<string, unknown>) => string;
}

class MissingArgument extends Error {
  constructor(readonly arg: string) {
    super(`missing argument: ${arg}`);
  }
}

function arg(args: Record<string, unknown>, key: string): unknown {
  if (args[key] === undefined) throw new MissingArgument(key);
  return args[key];
}

function safePath(raw: string): string {
  const p = realOrResolved(resolve(WORKSPACE, raw));
  const rel = relative(WORKSPACE, p);
  if (rel === ".." || rel.startsWith(".." + sep) || isAbsolute(rel)) {
    throw new Error(`path escapes workspace: ${raw}`);
  }
  return p;
}

function echo(args: Record<string, unknown>): string {
  return String(arg(args, "text"));
}

function readFile(args: Record<string, unknown>): string {
  const path = safePath(String(arg(args, "path")));
  const text = readFileSync(path, "utf-8");
  return text.slice(0, 4000) + (text.length > 4000 ? "\n...[truncated]" : "");
}

function listDir(args: Record<string, unknown>): string {
  const path = safePath(args.path === undefined ? "." : String(args.path));
  const entries = readdirSync(path, { withFileTypes: true })
    .map((d) => d.name + (d.isDirectory() ? "/" : ""))
    .sort();
  return entries.slice(0, 200).join("\n") || "(empty)";
}

export const TOOLS: Tool[] = [
  {
    name: "echo",
    description: "Return the given text unchanged. Useful for testing the tool loop.",
    inputSchema: {
      type: "object",
      properties: { text: { type: "string" } },
      required: ["text"],
    },
    zodShape: { text: z.string() },
    fn: echo,
  },
  {
    name: "read_file",
    description: "Read a UTF-8 text file inside the workspace (first 4000 chars).",
    inputSchema: {
      type: "object",
      properties: { path: { type: "string", description: "Path relative to the workspace." } },
      required: ["path"],
    },
    zodShape: { path: z.string().describe("Path relative to the workspace.") },
    fn: readFile,
  },
  {
    name: "list_dir",
    description: "List entries of a directory inside the workspace.",
    inputSchema: {
      type: "object",
      properties: {
        path: { type: "string", description: "Relative directory; defaults to '.'." },
      },
    },
    zodShape: {
      path: z.string().describe("Relative directory; defaults to '.'.").optional(),
    },
    fn: listDir,
  },
];

const BY_NAME = new Map(TOOLS.map((t) => [t.name, t]));

/** Tool definitions in the shape the Messages API expects. */
export function anthropicSpecs(): Array<{ name: string; description: string; input_schema: Record<string, unknown> }> {
  return TOOLS.map((t) => ({ name: t.name, description: t.description, input_schema: t.inputSchema }));
}

/** Run a tool by name. Returns [outputText, isError]. Never throws. */
export function execute(name: string, args: Record<string, unknown>): [string, boolean] {
  const tool = BY_NAME.get(name);
  if (!tool) return [`unknown tool: ${name}`, true];
  try {
    return [tool.fn(args), false];
  } catch (exc) {
    // tool errors go back to the model, not up the stack
    if (exc instanceof MissingArgument) return [exc.message, true];
    const err = exc as Error;
    return [`${err.name}: ${err.message}`, true];
  }
}
