## skill bundled with python code


Yes. A Claude plugin can bundle a skill together with Python scripts, and the plugin can be installed in Claude Desktop. The skill's instructions tell Claude when and how to run the script, and Claude runs it with its shell tool.

**Typical layout**

```
my-plugin/
├── .claude-plugin/
│   └── plugin.json          # manifest: name, version, description
└── skills/
    └── my-skill/
        ├── SKILL.md         # instructions: when to use it, how to run the script
        ├── scripts/
        │   └── do_thing.py  # the Python code
        ├── requirements.txt # optional dependencies
        └── reference.md     # optional extra docs
```

The Claude Code plugin docs show the same idea: skills are discovered automatically when the plugin is installed, and a skill folder can include a `scripts/` directory. Plugins also can include other pieces, such as agents and hooks, which are scripts that run at defined points in a session.

**Installing it**

In Claude Desktop, open Customize, then Plugins. From there you can browse the marketplace, add another marketplace by URL, or upload a plugin file you already have. On Team and Enterprise plans, an administrator can also require a plugin for everyone in the organization. I'd check the exact menu labels in your app, since the UI may have changed.

**Things to know**

- **Dependencies:** Scripts run in Claude's workspace, not on your machine, so any imports the script needs have to be installed there, usually with `pip install -r requirements.txt`. The workspace's network access is limited to package registries and a few other hosts, so the script can't freely call arbitrary websites.
- **Access to your files:** The script can only see files that are in the workspace or that you attach or connect. It can't reach your local disk unless the desktop app is connected to a folder.
- **Execution vs. instructions:** A skill is instructions plus optional scripts. If you need Claude to call Python functions as structured tools with defined inputs and outputs, package the code as an MCP server instead. A plugin can bundle an MCP server through an `.mcp.json` file, and Claude Desktop can also run local MCP servers. Which option fits depends on whether you want Claude to run a script on demand or call tools with a stable interface.
- **Trust:** Any code you install runs with the access the plugin gets, so install only plugins from sources you trust.

If you tell me what the Python code should do, I can scaffold a plugin with a skill, a script, and a manifest that you can install and test.

