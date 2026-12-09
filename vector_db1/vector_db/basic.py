from pathlib import Path

import lancedb
from sentence_transformers import SentenceTransformer

# Anchored to the project folder so populate and search find the same database
# no matter which directory the script is started from.
DB_PATH = Path(__file__).resolve().parent.parent / "lancedb_data"
TABLE_NAME = "docs"


class BasicPulator:

    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")   # 384-dim, runs on CPU
        self.db = lancedb.connect(str(DB_PATH))                # a folder, no server

    def populate(self):
        docs = [
            {"id": 1, "topic": "databases", "text": "SQLite is a small embedded relational database stored in a single file."},
            {"id": 2, "topic": "databases", "text": "Vector databases store embeddings and find the most similar items to a query."},
            {"id": 4, "topic": "food",      "text": "Bananas are a good source of potassium and fibre."},
        ]

        # 1. Embed and store
        vecs = self.model.encode([d["text"] for d in docs], normalize_embeddings=True)
        records = [{**d, "vector": v.tolist()} for d, v in zip(docs, vecs)]
        table = self.db.create_table(TABLE_NAME, data=records, mode="overwrite")


    def _open_table(self):
        # Opens the table written by an earlier populate() run.
        try:
            return self.db.open_table(TABLE_NAME)
        except Exception as exc:
            raise RuntimeError(
                f"Table '{TABLE_NAME}' not found in {DB_PATH}. Run populate() first. ({exc})"
            ) from None

    def search(self):
        # 2. Retrieve
        table = self._open_table()
        q = self.model.encode(["how do I find similar embeddings?"], normalize_embeddings=True)[0].tolist()
        hits = table.search(q, vector_column_name="vector").metric("cosine").limit(2).to_list()
        for h in hits:
            print(h["id"], round(1 - h["_distance"], 3), h["text"])   # similarity = 1 - distance

        # Metadata filter: only search within a topic
        hits = (table.search(q, vector_column_name="vector")
                .metric("cosine")
                .where("topic = 'food'", prefilter=True)
                .limit(2).to_list())


