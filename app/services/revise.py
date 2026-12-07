"""Revise mode, the mistake index and mistake tips.

Revise mode: on a question solved before, the student first writes their approach from memory.
pseudo_check marks our key points hit / missed. Then:
  - missed key points go to `missed_points` (the student's mistake index, with an embedding each),
  - remembered / partly on a due revisit = that revisit is done (1-3-7 plan moves on);
    forgot = it comes back tomorrow (same revisit),
  - the same missed point 3+ times (in different questions) -> one mistake_tip for the Home page.
"""
import sqlite3
from datetime import timedelta

import numpy as np

from app.db import greatest_fn, now
from app.llm.client import call_llm
from app.llm.prompts import mistake_tip, pseudo_check
from app.services import method, xp

SAME = 0.82              # cosine similarity: two missed points are "the same mistake"
TIP_AFTER = 3            # missed in this many different questions -> a tip
XP_REVISE = {"remembered": 5, "partly": 3, "forgot": 1}   # once per question per day: trying to recall is the habit


def _embed(texts: list[str], embed_fn=None) -> list[bytes | None]:
    if not texts:
        return []
    try:
        if embed_fn is None:
            from app.rag.embed import embed as embed_fn
        return [np.asarray(v, dtype=np.float32).tobytes() for v in embed_fn(texts)]
    except Exception:             # embedding model not installed or unreachable: fall back to matching exact text
        return [None] * len(texts)


def missed_points(db: sqlite3.Connection, user_id: int, pattern: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM missed_points WHERE user_id = ?", [user_id]
    if pattern:
        sql, args = sql + " AND lower(pattern) = lower(?)", args + [pattern]
    return [dict(r) for r in db.execute(sql + " ORDER BY id DESC", args)]


def _norm(t: str) -> str:
    return " ".join(str(t).lower().split())


def similar(db: sqlite3.Connection, user_id: int, row: dict) -> list[dict]:
    """All missed points of this student that mean the same as `row` (including itself)."""
    rows = missed_points(db, user_id)
    if row.get("embedding") is not None:
        v = np.frombuffer(row["embedding"], dtype=np.float32)
        return [r for r in rows if (r["embedding"] is not None and float(np.frombuffer(r["embedding"], dtype=np.float32) @ v) >= SAME)
                or _norm(r["point"]) == _norm(row["point"])]
    return [r for r in rows if _norm(r["point"]) == _norm(row["point"])]


def grade(db: sqlite3.Connection, user_id: int, q: dict, text: str, hints_used: int, time_sec: int, *,
          embed_fn=None, providers=None, send=None) -> dict:
    """Grade one Revise mode answer and do everything that follows. Raises NoProviderError / LLMError."""
    llm = {k: v for k, v in (("providers", providers), ("send", send)) if v is not None}
    n = len(q["key_points"])
    if len(text.strip()) < pseudo_check.MIN_TEXT:
        data = pseudo_check.blank_result(n)
    else:
        db.commit()   # call_llm logs usage on its own connection: never keep a write open while it runs
        data, _ = call_llm(pseudo_check.NAME, pseudo_check.prompt(q, text, hints_used, time_sec), "Grade it. Return the JSON now.",
                           pseudo_check.make_validator(n), temperature=pseudo_check.TEMPERATURE, use_cache=False, **llm)
    stamp, today = now(), xp.today()
    missed = [q["key_points"][i - 1] for i in sorted(data["missed"])]
    embs = _embed(missed, embed_fn) if missed else []
    db.execute("INSERT INTO revise_log (user_id, question_id, result, hit, total, created_at) VALUES (?, ?, ?, ?, ?, ?)",
               (user_id, q["id"], data["result"], len(data["hit"]), n, stamp))
    for point, emb in zip(missed, embs):
        db.execute("INSERT INTO missed_points (user_id, question_id, title, pattern, point, embedding, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (user_id, q["id"], q["title"], q["pattern"], point, emb, stamp))

    out = {**data, "key_points": [{"n": i, "text": p, "hit": i in data["hit"]} for i, p in enumerate(q["key_points"], 1)],
           "revisit": None, "xp_earned": 0, "leveled_up": False, "tip_made": False}
    key = "q:" + q["id"]
    if data["result"] in ("remembered", "partly"):
        out["revisit"] = method.mark_done(db, user_id, key)
    else:   # forgot: the same revisit comes back tomorrow
        db.execute("UPDATE revisits SET due_on = ?, updated_at = ? WHERE user_id = ? AND item_key = ? AND stage < ? AND due_on <= ?",
                   (str(today + timedelta(days=1)), stamp, user_id, key, method.MASTERED, today.isoformat()))
    reason = f"revise:{today.isoformat()}:{q['id']}"
    if not db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, reason)).fetchone():
        before = xp.level_for(xp.total_xp(db, user_id))
        db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
                   (user_id, XP_REVISE[data["result"]], reason, stamp))
        out["xp_earned"] = XP_REVISE[data["result"]]
        out["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
        xp.bump_streak(db, user_id)
    out["progress"] = xp.progress(db, user_id)
    for point in missed:
        if maybe_make_tip(db, user_id, point, **llm):
            out["tip_made"] = True
            break
    return out


def maybe_make_tip(db: sqlite3.Connection, user_id: int, point: str, **llm) -> bool:
    """Same missed point in 3+ different questions and no tip for it yet at this count -> ask mistake_tip once."""
    row = db.execute("SELECT * FROM missed_points WHERE user_id = ? AND point = ? ORDER BY id DESC LIMIT 1", (user_id, point)).fetchone()
    if not row:
        return False
    same = similar(db, user_id, dict(row))
    titles = list(dict.fromkeys(r["title"] for r in same))
    if len(titles) < TIP_AFTER:
        return False
    for t in db.execute("SELECT point, count FROM mistake_tips WHERE user_id = ?", (user_id,)):
        if any(_norm(t["point"]) == _norm(r["point"]) for r in same) and t["count"] >= len(titles):
            return False                      # already told them about this one
    try:
        db.commit()   # (see grade): our writes are saved before the AI call logs its usage
        data, _ = call_llm(mistake_tip.NAME, mistake_tip.prompt(point, len(titles), titles, row["pattern"]),
                           "Return the JSON now.", mistake_tip.validate, temperature=mistake_tip.TEMPERATURE, **llm)
    except Exception:                         # a tip is a bonus: never fail the student's revise answer for it
        return False
    db.execute("INSERT INTO mistake_tips (user_id, point, count, tip, practice, created_at) VALUES (?, ?, ?, ?, ?, ?)",
               (user_id, point, len(titles), data["tip"].strip(), data["practice_question_hint"].strip(), now()))
    return True


def current_tip(db: sqlite3.Connection, user_id: int) -> dict | None:
    r = db.execute("SELECT id, point, count, tip, practice FROM mistake_tips WHERE user_id = ? AND dismissed = 0 ORDER BY id DESC LIMIT 1",
                   (user_id,)).fetchone()
    return dict(r) if r else None


def dismiss_tip(db: sqlite3.Connection, user_id: int, tip_id: int) -> bool:
    return db.execute("UPDATE mistake_tips SET dismissed = 1 WHERE id = ? AND user_id = ?", (tip_id, user_id)).rowcount > 0


# ---------- tutor hint ladder ----------

def hint_level(db: sqlite3.Connection, user_id: int, question_id: str) -> int:
    r = db.execute("SELECT hint_level FROM tutor_state WHERE user_id = ? AND question_id = ?", (user_id, question_id)).fetchone()
    return r["hint_level"] if r else 0


def set_hint_level(db: sqlite3.Connection, user_id: int, question_id: str, level: int) -> None:
    db.execute("INSERT INTO tutor_state (user_id, question_id, hint_level, updated_at) VALUES (?, ?, ?, ?)"
               f" ON CONFLICT(user_id, question_id) DO UPDATE SET hint_level = {greatest_fn(db)}(tutor_state.hint_level, excluded.hint_level),"
               " updated_at = excluded.updated_at", (user_id, question_id, level, now()))
