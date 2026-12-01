"""search(): find the chunks of our checked content closest in meaning to a student's doubt.

Two sources share one `chunks` table:
  - guided questions (question_id set): overview, key points, step explanations
  - the revision problem list (problem_id set): overview, key points

No vector database: we load every chunk from SQLite and compare with numpy.
That is fast enough for thousands of chunks (10,000 chunks: under 1 ms).
"""
import sqlite3

import numpy as np

from app.rag.embed import embed

SOURCES = {None: "", "questions": " AND question_id IS NOT NULL", "problems": " AND problem_id IS NOT NULL"}


def search(db: sqlite3.Connection, query: str, k: int = 4, embed_fn=embed, source: str | None = None) -> list[dict]:
    """Top k chunks as {question_id, problem_id, kind, text, score}, best first. [] if there are no chunks.

    source: None = everything, "questions" = guided questions only, "problems" = the revision list only.
    """
    rows = db.execute("SELECT question_id, problem_id, kind, text, embedding FROM chunks WHERE embedding IS NOT NULL"
                      + SOURCES[source]).fetchall()
    if not rows:
        return []
    matrix = np.stack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
    q = np.asarray(embed_fn([query]), dtype=np.float32)[0]
    scores = matrix @ q                      # rows are length 1 -> dot product = cosine similarity
    best = np.argsort(-scores)[:k]
    return [{"question_id": rows[i]["question_id"], "problem_id": rows[i]["problem_id"], "kind": rows[i]["kind"],
             "text": rows[i]["text"], "score": round(float(scores[i]), 4)} for i in best]


def source_of(db: sqlite3.Connection, hit: dict) -> dict | None:
    """Where a chunk came from, for the "From: ..." line: {kind, id, title}. None if that item is gone."""
    if hit.get("problem_id"):
        row = db.execute("SELECT title FROM problems WHERE id = ?", (hit["problem_id"],)).fetchone()
        return {"kind": "problem", "id": hit["problem_id"], "title": row["title"]} if row else None
    if hit.get("question_id"):
        row = db.execute("SELECT title FROM questions WHERE id = ?", (hit["question_id"],)).fetchone()
        return {"kind": "question", "id": hit["question_id"], "title": row["title"]} if row else None
    return None


def sources(db: sqlite3.Connection, hits: list[dict]) -> list[dict]:
    """Unique sources of these hits, best first."""
    out, seen = [], set()
    for h in hits:
        s = source_of(db, h)
        if s and (s["kind"], s["id"]) not in seen:
            seen.add((s["kind"], s["id"]))
            out.append(s)
    return out
