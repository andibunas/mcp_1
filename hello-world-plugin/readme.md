# hello-world plugin

A base plugin that shows the main pieces a Claude plugin can contain.

## Layout

```
hello-world-plugin/
├── .claude-plugin/plugin.json      # manifest: name, version, metadata
├── .mcp.json                       # remote MCP server (https URL, runs off your machine)
├── skills/hello-world/
│   ├── SKILL.md                    # skill instructions
│   └── scripts/hello.py            # Python script the skill runs
├── agents/greeter.md               # subagent Claude can delegate to
├── commands/about.md               # slash command: /hello-world:about
├── hooks/hooks.json                # SessionStart hook
└── README.md
```

## What each piece does

- **Skill** (`skills/`): instructions plus optional scripts. Claude loads it when a request matches its description.
- **Agent** (`agents/`): a separate assistant with its own system prompt and context.
- **Command** (`commands/`): a slash command. New plugins usually use skills instead.
- **Hook** (`hooks/hooks.json`): a shell command, HTTP call, or prompt that runs on a lifecycle event such as SessionStart or PostToolUse.
- **MCP server** (`.mcp.json`): external tools. A `type: "http"` server with an `https://` URL runs on a remote host, so it works in Claude Desktop (Cowork) and claude.ai without a local process. A `command`-based server runs on your computer instead.

## Before you ship it

1. Replace `https://example.com/mcp` in `.mcp.json` with your real server URL, or delete the entry. The placeholder will not connect.
2. Replace the author name and license in `plugin.json`.
3. Validate the manifest with `claude plugin validate ./hello-world-plugin` (Claude Code).
4. Upload the folder as a zip in Customize → Plugins, or install it with `claude --plugin-dir ./hello-world-plugin` for a test session.

## Not included

- `bin/` executables: Claude Desktop (Cowork) and claude.ai will refuse to install a plugin with a top-level `bin/`.
- LSP servers, output styles, themes, and `settings.json`: these load in Claude Code only.


# expanded

I added the other plugin pieces to the example and packaged it as `hello-world-plugin.zip`. `claude plugin validate` passes.

**What each piece is and what I added**

- **Skill** (`skills/hello-world/`): instructions plus the Python script. Claude loads it when a request matches its description. This was already there.
- **Agent** (`agents/greeter.md`): a subagent with its own system prompt and context. Claude can hand it a task, such as writing a greeting card. The frontmatter sets `name`, `description`, and `model`.
- **Slash command** (`commands/about.md`): runs as `/hello-world:about`. The Anthropic docs say new plugins should use skills instead, so treat this as an example of the older format.
- **Hook** (`hooks/hooks.json`): a shell command that runs on a lifecycle event. This one echoes a line at SessionStart. Hooks are the way to run code automatically, such as formatting after every file edit.
- **MCP server** (`.mcp.json`): gives Claude external tools. The entry uses `"type": "http"` with an `https://` URL, so the server runs on a remote host and not on your computer.

**Running an MCP server off your machine in Claude Desktop**

Claude Desktop runs plugins through Cowork. Cowork loads a remote MCP server that has a fixed URL, and you connect it from the plugin's Connectors tab. A local server started by a command loads only when the Cowork session runs on your computer. claude.ai ignores local servers entirely.

The `.mcp.json` in the example points to `https://example.com/mcp`, which is a placeholder. Replace it with your real server URL or delete the entry. The validator also flagged two items for the public directory: an icon and a privacy policy URL. You can ignore those for personal use.

**Other pieces I left out, and why**

- `bin/` executables: Cowork and claude.ai refuse to install a plugin that has a top-level `bin/` folder.
- LSP servers, output styles, themes, `settings.json`, monitors: these load only in Claude Code.

The README in the zip lists the layout and the steps to test and ship the plugin. I built this from my copy in `/home/claude`, not from the version you changed on your machine, so if you want your edit kept, tell me what changed and I'll merge it in.

