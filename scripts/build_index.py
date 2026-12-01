"""Build the doubt-helper index (RAG): cut our checked content into small chunks and embed them.

Safe to run many times (old chunks are deleted first):
    .venv/bin/python scripts/build_index.py
seed_db.py also runs this at the end.

Two sources:
  - guided questions (questions table, checked = 1): 3 chunks each (overview, key_points, steps)
  - the revision problem list (problems table, checked = 1): 2 chunks each (overview, key_points)
What NEVER goes in: hidden tests, brute_code, the full solution code, the recall quiz answers.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from app.db import get_db, init_db, now  # noqa: E402


def make_chunks(q: dict) -> list[dict]:
    """3 chunks for one guided question: overview, key_points, steps."""
    head = f"{q['title']} ({q.get('topic', '')} > {q.get('pattern', '')}). "
    explains = [s["explain"].strip() for s in q.get("steps", []) if s.get("explain", "").strip()]
    return [
        {"kind": "overview", "text": head + q["statement"].strip()},
        {"kind": "key_points", "text": head + "Key points: " + "; ".join(q.get("key_points", []))},
        {"kind": "steps", "text": head + "How to think: " + " ".join(explains)},
    ]


def make_problem_chunks(p: dict) -> list[dict]:
    """2 chunks for one revision problem: overview (what it asks) and key_points (how to solve it)."""
    head = f"{p['title']} ({p.get('topic', '')} > {p.get('pattern', '')}, {p.get('difficulty', '')}). "
    return [
        {"kind": "overview", "text": head + p.get("summary", "").strip()},
        {"kind": "key_points", "text": head + f"Pattern: {p.get('pattern', '')}. Key points: " + "; ".join(p.get("key_points", []))},
    ]


def _save(db, chunks: list[dict], embed_fn, stamp: str, question_id=None, problem_id=None) -> int:
    vectors = np.asarray(embed_fn([c["text"] for c in chunks]), dtype=np.float32)
    for c, vec in zip(chunks, vectors):
        db.execute("INSERT INTO chunks (question_id, problem_id, kind, text, embedding, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                   (question_id, problem_id, c["kind"], c["text"], vec.astype(np.float32).tobytes(), stamp))
    return len(chunks)


def build_index(db, embed_fn=None) -> int:
    """Rebuild chunks for every checked question and every checked problem. Returns how many chunks were saved."""
    if embed_fn is None:
        from app.rag.embed import embed as embed_fn
    stamp, saved = now(), 0
    for row in db.execute("SELECT id, data_json FROM questions WHERE checked = 1").fetchall():
        q = json.loads(row["data_json"])
        q.setdefault("title", row["id"])
        db.execute("DELETE FROM chunks WHERE question_id = ?", (row["id"],))
        saved += _save(db, make_chunks(q), embed_fn, stamp, question_id=row["id"])
    for row in db.execute("SELECT id, title, topic, pattern, difficulty, data_json FROM problems WHERE checked = 1").fetchall():
        p = {**json.loads(row["data_json"]), "title": row["title"], "topic": row["topic"], "pattern": row["pattern"],
             "difficulty": row["difficulty"]}
        db.execute("DELETE FROM chunks WHERE problem_id = ?", (row["id"],))
        saved += _save(db, make_problem_chunks(p), embed_fn, stamp, problem_id=row["id"])
    # items that were removed or unchecked lose their chunks too
    db.execute("DELETE FROM chunks WHERE question_id IS NOT NULL AND question_id NOT IN (SELECT id FROM questions WHERE checked = 1)")
    db.execute("DELETE FROM chunks WHERE problem_id IS NOT NULL AND problem_id NOT IN (SELECT id FROM problems WHERE checked = 1)")
    db.execute("DELETE FROM chunks WHERE question_id IS NULL AND problem_id IS NULL")
    return saved


if __name__ == "__main__":
    init_db()
    with get_db() as db:
        n = build_index(db)
    print(f"Saved {n} chunks for the doubt helper.")
