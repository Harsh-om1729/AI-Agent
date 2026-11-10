"""The student's own notes (short markdown), one per key.

Keys:  q:<our question id>   p:<pattern id>   m:<My Sheet item id>   w:<pasted problem key>
The same q: note shows on the Sheet tracker and on the question's Notes tab.
"""
import re
import sqlite3

from app.db import now

MAX_NOTE = 5000   # a full page of notes (the Notebook has a big writing page)
_W_KEY = re.compile(r"^w:[a-z0-9-]{1,90}$")
_CU_PATTERN = re.compile(r"^cu-[a-z0-9-]{1,60}$")


def valid_key(db: sqlite3.Connection, user_id: int, key: str) -> bool:
    from app.services import sheets   # avoid an import loop (sheets uses notes)
    if key.startswith("p:"):
        pid = key[2:]
        return pid in sheets.pattern_ids() or bool(_CU_PATTERN.match(pid))
    if key.startswith(("q:", "m:")):
        return sheets.valid_key(db, user_id, key)
    return bool(_W_KEY.match(key))


def get_many(db: sqlite3.Connection, user_id: int | None, keys: list[str] | None = None) -> dict[str, str]:
    """key -> body. All of the student's notes when keys is None."""
    if not user_id:
        return {}
    if keys is None:
        rows = db.execute("SELECT note_key, body FROM notes WHERE user_id = ?", (user_id,))
    else:
        if not keys:
            return {}
        marks = ",".join("?" * len(keys))
        rows = db.execute(f"SELECT note_key, body FROM notes WHERE user_id = ? AND note_key IN ({marks})", (user_id, *keys))
    return {r["note_key"]: r["body"] for r in rows}


def get(db: sqlite3.Connection, user_id: int, key: str) -> str:
    return get_many(db, user_id, [key]).get(key, "")


def save(db: sqlite3.Connection, user_id: int, key: str, body: str) -> str:
    """Save (or delete when empty). Returns what was stored."""
    body = body.strip()[:MAX_NOTE]
    if not body:
        db.execute("DELETE FROM notes WHERE user_id = ? AND note_key = ?", (user_id, key))
        return ""
    db.execute("INSERT INTO notes (user_id, note_key, body, updated_at) VALUES (?, ?, ?, ?)"
               " ON CONFLICT(user_id, note_key) DO UPDATE SET body = excluded.body, updated_at = excluded.updated_at",
               (user_id, key, body, now()))
    return body
