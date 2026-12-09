<<<<<<< HEAD
"""Revision engine: a quick recall quiz that brings problems back at the right time.

Which problems: everything the student ticked Done / Revise or solved on our site (our sheet),
plus My Sheet items that have a note.

Question types (no AI needed, answers come from our own data):
- pattern: "Which pattern fits <title>?"
- time:    "Time complexity of the best solution for <title>?"  (only questions in our bank)
- note:    "You wrote: '<note>'. Which problem was it for?"

Boxes 0-4 bring a problem back after 1, 3, 7, 15, 30 days:
right answer = one box up, wrong answer = back to box 0 (tomorrow).
"""
import random
import sqlite3
from datetime import date, datetime, time, timedelta, timezone

from app.db import now
from app.services import bank, notes, sheets, xp

INTERVAL_DAYS = [1, 3, 7, 15, 30]
QUIZ_SIZE = 5
XP_RIGHT = 2
XP_PER_DAY = 20          # recall XP cap per day
TIME_CHOICES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(2^n)"]


def _norm(s: str) -> str:
    return "".join(str(s).lower().replace("²", "^2").replace("·", "").replace("*", "").split())


def ist_day_start_utc(on: date | None = None) -> str:
    start = datetime.combine(on or xp.today(), time(0), tzinfo=xp.STUDENT_TZ).astimezone(timezone.utc)
    return start.isoformat(timespec="seconds")


# ---------- what can be asked ----------

def _pool(db: sqlite3.Connection, user_id: int) -> list[dict]:
    note = notes.get_many(db, user_id)
    items = []
    for t in sheets.our_sheet(db, user_id)["topics"]:
        for it in t["items"]:
            if it["status"] in ("done", "revise"):
                items.append({**it, "note": note.get(it["key"], "")})
    for name in ("my_sheet",):       # other sheets: problems the student wrote a note for
        for t in getattr(sheets, name)(db, user_id)["topics"]:
            for it in t["items"]:
                if len(it["note"]) >= 8:
                    items.append(it)
    return items


def _kinds(it: dict) -> list[str]:
    kinds = []
    if it["key"].startswith("q:"):
        kinds.append("pattern")
        if it.get("question_id"):
            kinds.append("time")
    if len(it.get("note", "")) >= 8:
        kinds.append("note")
    return kinds


def _boxes(db: sqlite3.Connection, user_id: int) -> dict[str, sqlite3.Row]:
    return {r["item_key"]: r for r in db.execute("SELECT item_key, box, due_on FROM recall WHERE user_id = ?", (user_id,))}


def due_count(db: sqlite3.Connection, user_id: int, on: date | None = None) -> int:
    """Problems waiting for recall today: due boxes + problems never quizzed."""
    today = (on or xp.today()).isoformat()
    boxes = _boxes(db, user_id)
    return sum(1 for it in _pool(db, user_id) if _kinds(it) and (it["key"] not in boxes or boxes[it["key"]]["due_on"] <= today))


def answered_today(db: sqlite3.Connection, user_id: int) -> bool:
    return db.execute("SELECT 1 FROM recall WHERE user_id = ? AND updated_at >= ?", (user_id, ist_day_start_utc())).fetchone() is not None


# ---------- making a quiz ----------

def _answer(db: sqlite3.Connection, user_id: int, kind: str, key: str) -> tuple[str, str] | None:
    """(right answer, short explanation), worked out again from our data, so the page can't fake it."""
    if key.startswith("q:"):
        it = sheets.our_item(key[2:])
        if not it:
            return None
        if kind == "pattern":
            return it["pattern"], f"{it['title']} → {it['pattern']}. {it['idea']}".strip()
        if kind == "time":
            q = bank.load(db, it["id"])
            if not q:
                return None
            s = q["solution"]
            return s["time"], f"Best solution for {it['title']}: time {s['time']}, space {s.get('space', '?')}."
        if kind == "note":
            return it["title"], f"That was your note for {it['title']}."
    if key.startswith("m:") and kind == "note" and key[2:].isdigit():
        row = db.execute("SELECT title FROM sheet_items WHERE id = ? AND user_id = ?", (int(key[2:]), user_id)).fetchone()
        if row:
            return row["title"], f"That was your note for {row['title']}."
    return None


def _question(db: sqlite3.Connection, user_id: int, it: dict, kind: str, titles: list[str], rng: random.Random) -> dict | None:
    got = _answer(db, user_id, kind, it["key"])
    if not got:
        return None
    right = got[0]
    if kind == "pattern":
        others = [p for p in sorted(set(sheets.pattern_ids().values())) if _norm(p) != _norm(right)]
        prompt = f"Which pattern fits “{it['title']}”?"
    elif kind == "time":
        others = [c for c in TIME_CHOICES if _norm(c) != _norm(right)]
        prompt = f"Time complexity of the best solution for “{it['title']}”?"
    else:
        others = [t for t in set(titles) if _norm(t) != _norm(right)]
        text = it["note"].strip().replace("\n", " ")
        prompt = f"You wrote: “{text[:140]}{'…' if len(text) > 140 else ''}” Which problem was it for?"
    if len(others) < 2:
        return None
    options = [right] + rng.sample(others, 2)
    rng.shuffle(options)
    return {"qid": f"{kind}|{it['key']}", "kind": kind, "title": it["title"], "prompt": prompt, "options": options}


def make_quiz(db: sqlite3.Connection, user_id: int, size: int = QUIZ_SIZE, seed: int | None = None) -> dict:
    rng = random.Random(seed)
    today = xp.today().isoformat()
    pool = [it for it in _pool(db, user_id) if _kinds(it)]
    boxes = _boxes(db, user_id)
    due = sorted((it for it in pool if it["key"] in boxes and boxes[it["key"]]["due_on"] <= today),
                 key=lambda it: boxes[it["key"]]["due_on"])
    fresh = [it for it in pool if it["key"] not in boxes]
    later = [it for it in pool if it["key"] in boxes and boxes[it["key"]]["due_on"] > today]
    rng.shuffle(fresh)
    rng.shuffle(later)
    titles = [it["title"] for it in pool] + [it["title"] for it in sheets.our_items()]
    questions = []
    for it in due + fresh + later:
        if len(questions) >= size:
            break
        kinds = _kinds(it)
        rng.shuffle(kinds)
        q = next((q for k in kinds if (q := _question(db, user_id, it, k, titles, rng))), None)
        if q:
            q["due"] = it in due or it in fresh
            questions.append(q)
    return {"questions": questions, "due": len(due) + len(fresh), "pool": len(pool)}


# ---------- answering ----------

def answer(db: sqlite3.Connection, user_id: int, qid: str, choice: str) -> dict:
    """Check one answer, move the problem's box, give XP. Raises ValueError for a bad qid."""
    kind, _, key = qid.partition("|")
    if kind not in ("pattern", "time", "note") or not sheets.valid_key(db, user_id, key):
        raise ValueError("Unknown quiz question.")
    got = _answer(db, user_id, kind, key)
    if not got:
        raise ValueError("Unknown quiz question.")
    right, explain = got
    correct = _norm(choice) == _norm(right)

    today = xp.today()
    row = db.execute("SELECT box, due_on FROM recall WHERE user_id = ? AND item_key = ?", (user_id, key)).fetchone()
    was_due = row is None or row["due_on"] <= today.isoformat()
    if correct and not was_due:          # extra practice before it's due: keep the schedule
        box, due_on = row["box"], row["due_on"]
    else:
        box = min((row["box"] + 1) if row else 1, len(INTERVAL_DAYS) - 1) if correct else 0
        due_on = (today + timedelta(days=INTERVAL_DAYS[box])).isoformat()
    db.execute("INSERT INTO recall (user_id, item_key, box, due_on, last_result, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
               " ON CONFLICT(user_id, item_key) DO UPDATE SET box = excluded.box, due_on = excluded.due_on,"
               " last_result = excluded.last_result, updated_at = excluded.updated_at",
               (user_id, key, box, due_on, "right" if correct else "wrong", now()))

    out = {"correct": correct, "answer": right, "explain": explain, "next_on": due_on,
           "xp_earned": 0, "leveled_up": False, "capped": False}
    if correct:
        reason = f"recall:{today.isoformat()}:{qid}"
        given = db.execute("SELECT COALESCE(SUM(amount), 0) AS n FROM xp_events WHERE user_id = ? AND reason LIKE ?",
                           (user_id, f"recall:{today.isoformat()}:%")).fetchone()["n"]
        already = db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, reason)).fetchone()
        if already:
            pass
        elif given >= XP_PER_DAY:
            out["capped"] = True
        else:
            before = xp.level_for(xp.total_xp(db, user_id))
            db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
                       (user_id, XP_RIGHT, reason, now()))
            out["xp_earned"] = XP_RIGHT
            out["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
        xp.bump_streak(db, user_id)      # remembering counts as practice
    out["progress"] = xp.progress(db, user_id)
    return out
=======
"""Revision engine (built in Week 4).

Boxes 0-4 bring a solved question back after these many days:
remembered = up a box, partly = same box, forgot = box 0, used hints = max one box up.
"""

INTERVAL_DAYS = [1, 3, 7, 15, 30]
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
