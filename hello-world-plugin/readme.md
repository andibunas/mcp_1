# hello-world plugin

A base plugin for building Claude plugins. It includes a greeting skill, a subagent, a slash command, a SessionStart hook, a remote MCP server entry, and three ways to get code independently reviewed.

## Layout

```
hello-world-plugin/
├── .claude-plugin/plugin.json          # manifest
├── .mcp.json                           # remote MCP server entry (placeholder URL)
├── agents/
│   ├── greeter.md                      # greeting subagent (example)
│   ├── code-reviewer.md                # SHARED: independent reviewer (used by A, B, and C)
│   └── coder.md                        # VARIANT B: main coding agent
├── skills/
│   ├── hello-world/                    # greeting skill + scripts/hello.py (example)
│   └── implement-with-review/SKILL.md  # VARIANT A: review loop run from the main session
├── commands/about.md                   # slash command (example)
├── hooks/hooks.json                    # SessionStart (example) + VARIANT C PostToolUse hook
├── scripts/
│   ├── hello.py                        # greeting script (example)
│   └── review_hook.py                  # VARIANT C: hook script
└── README.md
```

## Shared piece: the reviewer

`agents/code-reviewer.md` is an independent reviewer. It is a subagent, so it starts with a fresh context. It sees only the task message that the caller writes. Its frontmatter sets `omitClaudeMd: true` so project instructions don't reach it, and it has only `Read`, `Grep`, and `Glob` tools. Its last line is `VERDICT: PASS` or `VERDICT: FAIL`.

Keep this file if you use Variant A or B. If you use only Variant C, you can keep it too, because the hook's review process reads the same instructions. Delete it only when you use none of the three variants.

## Variant A: skill-driven review loop

**What it is.** The skill `implement-with-review` runs in your main session. When you invoke it, Claude writes the code, calls `code-reviewer` through the Agent tool with only the requirements and file paths, reads the verdict, and asks you before fixing anything on FAIL. It works in Claude Code and in Cowork, and it runs only when you invoke the skill.

**How to use it.** Invoke the skill with your requirements in the message, for example `/hello-world:implement-with-review` followed by the spec.

**Important.** Set `CLAUDE_CODE_FORK_SUBAGENT=0` before you start Claude Code. In interactive sessions, forks are on by default, and forks inherit the whole conversation, which would expose the implementation notes to the reviewer. Without this setting, the reviewer also may not wait for the code review to finish.

**To remove if not used:** delete `skills/implement-with-review/`.

## Variant B: main coding agent

**What it is.** `agents/coder.md` is a custom main agent. Its system prompt contains the same review loop as Variant A. You select it for a whole session, so the review loop becomes the behavior of the main session, not a skill you call.

**How to use it.** In Claude Code, start a session with `claude --agent hello-world:coder`. Plugin-provided agents can be selected by name. Check the exact name form on your version. Claude Desktop (Cowork) has no `--agent` flag, so use Variant A there.

**Notes.** A custom main agent replaces the default Claude Code system prompt, so its behavior is stricter than a skill's. Variant A is the better choice if you want the review step only some of the time.

**To remove if not used:** delete `agents/coder.md`.

## Variant C: PostToolUse hook

**What it is.** After every `Write` or `Edit`, `scripts/review_hook.py` runs a review in a separate `claude -p` process. That process receives only `REQUIREMENTS.md` from the project folder and the changed file's path, with the recursion guard set, so the hook doesn't start a review inside the review. The hook returns the verdict to the main session as `additionalContext`. It doesn't block the edit, and it doesn't change code. Claude sees the verdict next to the tool result and then asks you before fixing a failure.

**Trade-offs.**
- The hook has no access to your requirements, so it needs `REQUIREMENTS.md` in the project folder. This is the one place in the plugin where a requirements file is necessary.
- The hook runs on every write, so it adds one full review per edit.
- The hook can't wait for your decision. It can only report.
- Check the `claude -p` command-line behavior on your version before you rely on it. The script assumes `claude -p "<prompt>"` prints the reply and that the hook input includes `tool_input.file_path` and `cwd`.

**How to use it.** Put `REQUIREMENTS.md` in the project folder. Then edit files normally. Each write triggers a review.

**To remove if not used:** in `hooks/hooks.json`, delete the whole `PostToolUse` block, and delete `scripts/review_hook.py`. Keep the `SessionStart` block unless you want to remove the example too. You can also delete `REQUIREMENTS.md` from projects that don't use the hook.

## Use only one review variant

Variants A, B, and C each run a review, so enabling more than one causes duplicate reviews. Pick one.

- Variant A: keep `skills/implement-with-review/` and `agents/code-reviewer.md`. Remove `agents/coder.md`, the `PostToolUse` block, and `scripts/review_hook.py`.
- Variant B: keep `agents/coder.md` and `agents/code-reviewer.md`. Remove the skill folder, the `PostToolUse` block, and `scripts/review_hook.py`.
- Variant C: keep `scripts/review_hook.py`, the `PostToolUse` block, and `agents/code-reviewer.md`. Remove the skill folder and `agents/coder.md`.

## Example pieces (not part of the review)

- `skills/hello-world/` and `scripts/hello.py`: a greeting skill and script. Remove them when you build your own skill.
- `agents/greeter.md`: a greeting subagent.
- `commands/about.md`: a slash command. New plugins usually use skills instead.
- `hooks/hooks.json` `SessionStart` block: prints a line at session start.
- `.mcp.json`: a remote MCP server with a placeholder URL. Replace the URL or delete the entry.

## Before you ship it

1. Replace the placeholder URL in `.mcp.json` or delete the entry.
2. Replace the author name and license in `plugin.json`.
3. Run `claude plugin validate ./hello-world-plugin`.
4. Install with Customize → Plugins (upload the zip), or test with `claude --plugin-dir ./hello-world-plugin`.

## Not included

- `bin/` executables: Cowork and claude.ai won't install a plugin with a top-level `bin/`.
- LSP servers, output styles, themes, and `settings.json`: Claude Code only.
