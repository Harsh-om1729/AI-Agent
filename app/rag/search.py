"""search(): find the chunks of our question content closest in meaning to a student's doubt.

No vector database: we load every chunk from SQLite and compare with numpy.
That is fast enough for thousands of chunks.
"""
import sqlite3

import numpy as np

from app.rag.embed import embed


def search(db: sqlite3.Connection, query: str, k: int = 4, embed_fn=embed) -> list[dict]:
    """Top k chunks as {question_id, kind, text, score}, best first. [] if there are no chunks."""
    rows = db.execute("SELECT question_id, kind, text, embedding FROM chunks WHERE embedding IS NOT NULL").fetchall()
    if not rows:
        return []
    matrix = np.stack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
    q = np.asarray(embed_fn([query]), dtype=np.float32)[0]
    scores = matrix @ q                      # rows are length 1 -> dot product = cosine similarity
    best = np.argsort(-scores)[:k]
    return [{"question_id": rows[i]["question_id"], "kind": rows[i]["kind"], "text": rows[i]["text"],
             "score": round(float(scores[i]), 4)} for i in best]
