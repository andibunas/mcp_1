# Plan: LanceDB population module

## Goal

Add a small submodule class that populates a LanceDB vector database. The database lives in a `data/` folder relative to the project. Population is triggered from `main.py` by a command line parameter.

## Decisions (from user)

- **Records:** support both a built-in sample set and a file in `data/`.
- **Vectors:** support all three flows, chosen by a parameter: random, embedding model, and vectors already in the source file.
- **Existing table:** append rows by default. An extra parameter wipes the table first.
- **`data/`:** git-ignored.

## Proposed changes

1. **`requirements.txt`**: add `lancedb`. Add an embedding model package only if the model flow is kept (see open questions).
2. **`vector_db/__init__.py`** and **`vector_db/populator.py`** (new submodule):
   - `LanceDBPopulator` class.
   - `__init__(db_path, table_name)`: connect to LanceDB once and keep the connection. `db_path` defaults to `<project>/data/`, resolved from the file location, not the working directory. Create the folder here. Failures are logged clearly.
   - `populate(records_source, vector_mode, wipe=False)`: optionally drop the table, create it if missing, then append rows.
   - Records source: `sample` (built-in list) or `file` (JSON in `data/`).
   - Vector mode: `random` (fixed dimension), `model` (embedding model), or `file` (vector field already in the record).
3. **`main.py`**: `argparse` with these flags:
   - `--populate`: run the populator. Without it, keep the current hello world output.
   - `--source {sample,file}` (default `sample`)
   - `--file PATH` (default `data/records.json`, used when `--source file`)
   - `--vectors {random,model,file}` (default `random`)
   - `--wipe`: drop the table before inserting
4. **`.gitignore`**: add `data/`.
5. **`README.md`**: document the new flags, examples, expected output, and new files.
6. **`plan.md`**: keep in sync if the design changes.

## Open questions

- Embedding model for the `model` flow (for example `sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions)? This adds a large dependency and a model download on first use.
- Table name: default `records` is proposed.

## Not yet approved

No code changes until you approve this plan.

## Verification

- Run `python3 main.py --populate`, then confirm the table exists in `data/` and row count matches.
- Run `python3 main.py` with no flag and confirm the hello world output is unchanged.
- Run the code-review step from the global CLAUDE.md after writing code.
