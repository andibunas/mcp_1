# CLAUDE.md — vector_db

Python project that populates a LanceDB vector database in `data/`. Entry point is `main.py`; `--populate` runs the population logic in `vector_db/populator.py`. Without flags, `main.py` only prints a hello world message.

## Keep the README up to date

[README.md](README.md) explains how to set up and run this project. Whenever you change anything that affects how to set up, run, or use the project, update README.md in the same change. This includes:

- Python version requirement
- Setup or install steps (`requirements.txt`, virtual environment)
- How to run the script or any new entry point
- Expected output
- Files listed in the README, when files are added, renamed, or removed

Do not wait to be asked. If a change makes the README wrong, fix it.


## Planning first
when a new prompt comes in and it looks like it should use some planning and user didn't ask to plan, ask them using AskUserQuestion if a plan should be made first.