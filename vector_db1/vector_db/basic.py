from functools import lru_cache
from pathlib import Path

import lancedb
from sentence_transformers import SentenceTransformer

# Anchored to the project folder so populate and search find the same database
# no matter which directory the script is started from.
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "basic"
TABLE_NAME = "docs"
MODEL_NAME = "all-MiniLM-L6-v2"   # 384-dim, runs on CPU. Must match between populate and search.


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    # Loaded on first use, then kept for the rest of the process.
    return SentenceTransformer(MODEL_NAME)


class BasicPopulator:

    def __init__(self):
        self.model = _get_model()                              # shared by all instances
        self.db = lancedb.connect(str(DB_PATH))                # a folder, no server

    def populate(self) -> int:
        docs = [
            {"id": 1, "topic": "databases", "text": "SQLite is a small embedded relational database stored in a single file."},
            {"id": 2, "topic": "databases", "text": "Vector databases store embeddings and find the most similar items to a query."},
            {"id": 4, "topic": "food",      "text": "Bananas are a good source of potassium and fibre."},
        ]

        # 1. Embed and store
        vecs = self.model.encode([d["text"] for d in docs], normalize_embeddings=True)
        records = [{**d, "vector": v.tolist()} for d, v in zip(docs, vecs)]
        
        self.db.create_table(TABLE_NAME, data=records, mode="overwrite")
        return len(records)

    def _open_table(self):
        # Opens the table written by an earlier populate() run.
        try:
            return self.db.open_table(TABLE_NAME)
        except Exception as exc:
            raise RuntimeError(
                f"Table '{TABLE_NAME}' not found in {DB_PATH}. Run populate() first. ({exc})"
            ) from None

    def search(self, query: str, topic: str | None = None, limit: int = 2) -> list[dict]:
        """Return the closest rows to `query`, optionally only rows with this topic."""
        table = self._open_table()
        q = self.model.encode([query], normalize_embeddings=True)[0].tolist()
        search = (table.search(q, vector_column_name="vector")
                  .metric("cosine")
                  .select(["id", "topic", "text", "_distance"]))
        if topic is not None:
            # Single quotes are doubled so the topic cannot change the filter expression.
            safe_topic = topic.replace("'", "''")
            search = search.where(f"topic = '{safe_topic}'", prefilter=True)
        hits = search.limit(limit).to_list()
        # Similarity = 1 - cosine distance.
        return [
            {"id": h["id"], "topic": h["topic"], "text": h["text"],
             "similarity": round(1 - h["_distance"], 3)}
            for h in hits
        ]
