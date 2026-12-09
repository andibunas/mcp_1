# Vector Database Project

A Python project that populates a LanceDB vector database stored in `data/`.

## Requirements

- Python 3.11 or newer (required by the pinned `lancedb` and `sentence-transformers`). The hello-world run works on older Python, but `--populate` does not.

## Setup

From this folder (`vector_db1/`):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The first run with `--vectors model` downloads the embedding model `sentence-transformers/all-MiniLM-L6-v2` (about 90 MB).

## Run

Hello world (no database work):

```bash
python3 main.py
```

Expected output:

```
Hello, world! Vector database project is up and running.
```

Populate the database:

```bash
python3 main.py --populate
```

Expected output:

```
Inserted 8 rows into 'records' at <project>/data (table now has 8 rows).
```

Running it again appends 8 more rows. Ids are not unique across runs: sample records and records without an `id` reuse ids 1, 2, 3, and so on. Use `--wipe` to start over.

### Options (use with `--populate`)

| Flag | Values | Default | Meaning |
| --- | --- | --- | --- |
| `--populate` | | off | Populate the table. Required for the options below. |
| `--source` | `sample`, `file` | `sample` | Built-in sample records, or a JSON file. |
| `--file PATH` | path | `data/records.json` | JSON file to read. Requires `--source file`. Relative paths are resolved from the project folder, so the command works from any directory. |
| `--vectors` | `random`, `model`, `file` | `random` | `random`: 384-dimensional random vectors. `model`: embeddings from the sentence-transformers model. `file`: vectors from the JSON file. |
| `--wipe` | | off | Drop the existing table before inserting. |

Examples:

```bash
python3 main.py --populate --vectors model          # embed sample text with the model
python3 main.py --populate --wipe                   # replace the table with sample rows
python3 main.py --populate --source file --file data/records.json --vectors file
```

### JSON file format

`--source file` expects a JSON list. Each item needs a `text` string. `id` is optional (defaults to the position, starting at 1). `vector` is required when `--vectors file` is used.

```json
[
  {"id": 1, "text": "First record", "vector": [0.1, 0.2, 0.3]},
  {"id": 2, "text": "Second record", "vector": [0.4, 0.5, 0.6]}
]
```

All vectors in a table must have the same length. Appending vectors of a different length fails; use `--wipe` to replace the table.

## Files

- `main.py` — entry point and command line options
- `vector_db/populator.py` — `LanceDBPopulator` class that writes records and vectors to LanceDB
- `vector_db/__init__.py` — package marker and export
- `requirements.txt` — Python dependencies (`lancedb`, `sentence-transformers`)
- `data/` — LanceDB database files (created on first populate, git-ignored)
- `plan.md` — implementation plan
- `.gitignore` — ignores the virtual environment, Python cache files, and `data/`
