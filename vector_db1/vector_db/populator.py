"""Populate a LanceDB table with text records and their vectors."""

from __future__ import annotations

import json
import logging
import random
from pathlib import Path
from typing import Any

import lancedb
import pyarrow as pa

logger = logging.getLogger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "full"
DEFAULT_TABLE = "records"
DEFAULT_RECORDS_FILE = DATA_DIR / "records.json"

# Matches the output size of the default embedding model.
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
RANDOM_DIM = 384

SOURCES = ("sample", "file")
VECTOR_MODES = ("random", "model", "file")

SAMPLE_RECORDS: list[dict[str, Any]] = [
    {"id": 1, "text": "A vector database stores embeddings and finds similar items quickly."},
    {"id": 2, "text": "LanceDB is an embedded vector database built on the Lance format."},
    {"id": 3, "text": "Embeddings map text into points in a high-dimensional space."},
    {"id": 4, "text": "Approximate nearest neighbor search trades a little accuracy for speed."},
    {"id": 5, "text": "Metadata filters narrow vector search results to matching rows."},
    {"id": 6, "text": "Semantic search finds documents by meaning rather than exact keywords."},
    {"id": 7, "text": "Full-text search matches the words in a document."},
    {"id": 8, "text": "Hybrid search combines keyword scores with vector similarity."},
]


class LanceDBPopulator:
    """Inserts records and vectors into a LanceDB table.

    Setup (folder creation, connection, and the embedding model) happens once
    and is kept on the instance. The model is loaded on first use only.
    """

    def __init__(
        self,
        db_path: Path | str = DEFAULT_DB_PATH,
        table_name: str = DEFAULT_TABLE,
    ) -> None:
        self.db_path = Path(db_path)
        self.table_name = table_name
        self._model: Any | None = None
        try:
            self.db_path.mkdir(parents=True, exist_ok=True)
            self._db = lancedb.connect(str(self.db_path))
        except Exception:
            logger.exception("Could not open LanceDB at %s", self.db_path)
            raise RuntimeError(f"Could not open LanceDB at {self.db_path}") from None

    def populate(
        self,
        source: str = "sample",
        vectors: str = "random",
        records_file: Path | str | None = None,
        wipe: bool = False,
    ) -> tuple[int, int]:
        """Insert records and return (rows inserted, total rows in table).

        source: "sample" for the built-in records, or "file" for a JSON file.
        vectors: "random", "model" (embedding model), or "file" (vector in the JSON).
        wipe: drop the table before inserting.
        """
        if source not in SOURCES:
            raise ValueError(f"source must be one of {SOURCES}, got {source!r}")
        if vectors not in VECTOR_MODES:
            raise ValueError(f"vectors must be one of {VECTOR_MODES}, got {vectors!r}")

        records = self._load_records(source, records_file, vectors)
        vecs = self._make_vectors(records, vectors)
        table_data = self._to_arrow(records, vecs)

        if wipe and self._table_exists():
            self._db.drop_table(self.table_name)
            logger.info("Dropped existing table '%s'", self.table_name)

        if self._table_exists():
            table = self._db.open_table(self.table_name)
            existing_dim = table.schema.field("vector").type.list_size
            new_dim = len(vecs[0])
            if existing_dim != new_dim:
                raise ValueError(
                    f"Table '{self.table_name}' has {existing_dim}-dimensional vectors, "
                    f"but these are {new_dim}-dimensional. Use --wipe to replace the table."
                )
            table.add(table_data)
        else:
            table = self._db.create_table(self.table_name, data=table_data)

        total = table.count_rows()
        logger.info("Inserted %d rows into '%s'", len(records), self.table_name)
        return len(records), total

    def _table_exists(self) -> bool:
        # In lancedb 0.42.x table_exists takes a list of names.
        return bool(self._db.table_exists([self.table_name]))

    def _load_records(
        self,
        source: str,
        records_file: Path | str | None,
        vectors: str,
    ) -> list[dict[str, Any]]:
        if source == "sample":
            if vectors == "file":
                raise ValueError(
                    "Sample records have no vectors. Use --vectors random or --vectors model, "
                    "or use --source file."
                )
            raw = SAMPLE_RECORDS
        else:
            # Relative paths are resolved against the project folder, not the current directory.
            path = PROJECT_DIR / records_file if records_file else DEFAULT_RECORDS_FILE
            path = Path(path)
            if not path.is_file():
                raise ValueError(f"Records file not found: {path}")
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Records file is not valid JSON: {path} ({exc})") from None
            if not isinstance(raw, list):
                raise ValueError(f"Records file must contain a JSON list: {path}")

        if not raw:
            raise ValueError("No records to insert.")

        records: list[dict[str, Any]] = []
        for index, item in enumerate(raw):
            if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                raise ValueError(f"Record {index} must be an object with a string 'text' field.")
            if vectors == "file" and not isinstance(item.get("vector"), list):
                raise ValueError(f"Record {index} must have a 'vector' list when --vectors file.")
            records.append(
                {
                    "id": int(item.get("id", index + 1)),
                    "text": item["text"],
                    "vector": item.get("vector"),
                }
            )
        return records

    def _make_vectors(self, records: list[dict[str, Any]], vectors: str) -> list[list[float]]:
        if vectors == "random":
            rng = random.Random()
            return [[rng.uniform(-1.0, 1.0) for _ in range(RANDOM_DIM)] for _ in records]
        if vectors == "model":
            model = self._get_model()
            texts = [r["text"] for r in records]
            return model.encode(texts, convert_to_numpy=True).tolist()
        return [r["vector"] for r in records]

    def _get_model(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError:
                raise RuntimeError(
                    "The 'model' vector mode needs sentence-transformers. "
                    "Install it with: pip install -r requirements.txt"
                ) from None
            logger.info("Loading embedding model %s (first run downloads it)", MODEL_NAME)
            self._model = SentenceTransformer(MODEL_NAME)
        return self._model

    @staticmethod
    def _to_arrow(records: list[dict[str, Any]], vecs: list[list[float]]) -> pa.Table:
        dims = {len(v) for v in vecs}
        if len(dims) != 1:
            raise ValueError(f"All vectors must have the same length, got lengths {sorted(dims)}.")
        dim = dims.pop()
        return pa.table(
            {
                "id": pa.array([r["id"] for r in records], pa.int64()),
                "text": pa.array([r["text"] for r in records], pa.string()),
                "vector": pa.array(vecs, pa.list_(pa.float32(), dim)),
            }
        )
