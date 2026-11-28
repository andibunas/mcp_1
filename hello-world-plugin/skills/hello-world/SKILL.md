---
name: hello-world
description: Greets a person by name. Use when the user asks for a hello, a greeting, or says hello to someone by name.
---

# Hello World

This skill returns a greeting of the form `Hello <name>`.

## How to use

Run the bundled script with the person's name as the only argument:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/hello.py" "<name>"
```

If `${CLAUDE_SKILL_DIR}` is not set in this environment, use the path to the `scripts/hello.py` file inside this skill's folder.

The script prints the greeting to standard output. Return that output to the user as is.

## Notes

- If the user does not give a name, ask for one before running the script.
- The script takes only one argument. Wrap names that contain spaces in quotes.
