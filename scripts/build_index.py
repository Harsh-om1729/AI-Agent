"""Build the doubt-helper index: cut every CHECKED question into 3 small chunks and embed them.

Safe to run many times (old chunks of a question are deleted first):
    .venv/bin/python scripts/build_index.py
seed_db.py also runs this at the end.

What goes in a chunk: statement, key points, the "explain" line of each step.
What NEVER goes in: hidden tests, brute_code, the full solution code.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from app.db import get_db, init_db, now  # noqa: E402


def make_chunks(q: dict) -> list[dict]:
    """3 chunks for one question: overview, key_points, steps."""
    head = f"{q['title']} ({q.get('topic', '')} > {q.get('pattern', '')}). "
    explains = [s["explain"].strip() for s in q.get("steps", []) if s.get("explain", "").strip()]
    return [
        {"kind": "overview", "text": head + q["statement"].strip()},
        {"kind": "key_points", "text": head + "Key points: " + "; ".join(q.get("key_points", []))},
        {"kind": "steps", "text": head + "How to think: " + " ".join(explains)},
    ]


def build_index(db, embed_fn=None) -> int:
    """Rebuild chunks for every checked question. Returns how many chunks were saved."""
    if embed_fn is None:
        from app.rag.embed import embed as embed_fn
    stamp, saved = now(), 0
    for row in db.execute("SELECT id, data_json FROM questions WHERE checked = 1").fetchall():
        q = json.loads(row["data_json"])
        q.setdefault("title", row["id"])
        chunks = make_chunks(q)
        vectors = np.asarray(embed_fn([c["text"] for c in chunks]), dtype=np.float32)
        db.execute("DELETE FROM chunks WHERE question_id = ?", (row["id"],))
        for c, vec in zip(chunks, vectors):
            db.execute("INSERT INTO chunks (question_id, kind, text, embedding, updated_at) VALUES (?, ?, ?, ?, ?)",
                       (row["id"], c["kind"], c["text"], vec.astype(np.float32).tobytes(), stamp))
            saved += 1
    # questions that were removed or unchecked lose their chunks too
    db.execute("DELETE FROM chunks WHERE question_id NOT IN (SELECT id FROM questions WHERE checked = 1)")
    return saved


if __name__ == "__main__":
    init_db()
    with get_db() as db:
        n = build_index(db)
    print(f"Saved {n} chunks for the doubt helper.")
