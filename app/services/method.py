"""The study method, made into features:

- Revisit hard problems after 1, 3 and 7 days (table `revisits`).
  The student taps "😓 Hard" when they finish a problem. It comes back in Today's mission
  1 day later, then 3 days, then 7 days after they first marked it. Each revisit counts when they
  finish the problem again (guided steps) or get Accepted, on or after the due day.
- A notebook of mistakes (table `mistakes`) and patterns (pattern notes live in `notes`, key p:<id>).

All days are India days (xp.today()), like streaks.
"""
import json
import re
import sqlite3
from datetime import date, timedelta

from app.db import now
from app.services import notes, sheets, xp

REVISIT_DAYS = [1, 3, 7]          # days after marking it hard
MASTERED = len(REVISIT_DAYS)      # stage 3 = all revisits done
MAX_MISTAKES = 500
XP_MISTAKE = 2                    # first mistake logged per problem (or per day for general ones)
_W_KEY = re.compile(r"^w:[a-z0-9-]{1,90}$")


def valid_item(db: sqlite3.Connection, key: str, question_id: str | None) -> bool:
    """q:<real question id> or w:<pasted problem key>."""
    if key.startswith("q:"):
        qid = key[2:]
        return (question_id in (None, qid)) and db.execute("SELECT 1 FROM questions WHERE id = ?", (qid,)).fetchone() is not None
    return bool(_W_KEY.match(key)) and not question_id


# ---------- revisits ----------

def plan(db: sqlite3.Connection, user_id: int, *, key: str, title: str, question_id: str | None,
         problem_text: str | None, hard: bool, on: date | None = None) -> dict:
    """Hard -> comes back after 1, 3, 7 days. Easy -> remove any plan."""
    today = on or xp.today()
    if not hard:
        db.execute("DELETE FROM revisits WHERE user_id = ? AND item_key = ?", (user_id, key))
        return {"planned": False, "dates": []}
    db.execute(
        "INSERT INTO revisits (user_id, item_key, title, question_id, problem_text, stage, due_on, started_on, last_done, updated_at)"
        " VALUES (?, ?, ?, ?, ?, 0, ?, ?, NULL, ?)"
        " ON CONFLICT(user_id, item_key) DO UPDATE SET title = excluded.title, question_id = excluded.question_id,"
        " problem_text = COALESCE(excluded.problem_text, revisits.problem_text), stage = 0, due_on = excluded.due_on,"
        " started_on = excluded.started_on, last_done = NULL, updated_at = excluded.updated_at",
        (user_id, key, title, question_id, problem_text, (today + timedelta(days=REVISIT_DAYS[0])).isoformat(),
         today.isoformat(), now()))
    return {"planned": True, "dates": [(today + timedelta(days=d)).isoformat() for d in REVISIT_DAYS]}


def mark_done(db: sqlite3.Connection, user_id: int, key: str, on: date | None = None) -> dict | None:
    """The student solved it again. Counts only if a revisit is due (not early, once a day)."""
    today = on or xp.today()
    row = db.execute("SELECT stage, due_on, started_on, last_done FROM revisits WHERE user_id = ? AND item_key = ?",
                     (user_id, key)).fetchone()
    if not row or row["stage"] >= MASTERED or row["due_on"] > today.isoformat() or row["last_done"] == today.isoformat():
        return None
    stage = row["stage"] + 1
    if stage < MASTERED:   # keep the 1-3-7 gaps, counted from today (so a late revisit doesn't pile up)
        due = today + timedelta(days=REVISIT_DAYS[stage] - REVISIT_DAYS[stage - 1])
    else:
        due = today
    db.execute("UPDATE revisits SET stage = ?, due_on = ?, last_done = ?, updated_at = ? WHERE user_id = ? AND item_key = ?",
               (stage, due.isoformat(), today.isoformat(), now(), user_id, key))
    return {"stage": stage, "of": MASTERED, "mastered": stage == MASTERED, "next_on": None if stage == MASTERED else due.isoformat()}


def for_mission(db: sqlite3.Connection, user_id: int, on: date | None = None, limit: int = 3) -> list[dict]:
    """Revisits due today (oldest first), plus the ones already done today (shown with a tick)."""
    today = (on or xp.today()).isoformat()
    rows = db.execute(
        "SELECT * FROM revisits WHERE user_id = ? AND ((stage < ? AND due_on <= ?) OR last_done = ?)"
        " ORDER BY CASE WHEN last_done = ? THEN 0 ELSE 1 END, due_on LIMIT ?",
        (user_id, MASTERED, today, today, today, limit)).fetchall()
    out = []
    for r in rows:
        done = r["last_done"] == today
        n = r["stage"] if done else r["stage"] + 1      # which revisit this is (1, 2 or 3)
        out.append({"key": r["item_key"], "title": r["title"], "question_id": r["question_id"], "problem_text": r["problem_text"],
                    "done": done, "n": n, "day": REVISIT_DAYS[n - 1], "late": not done and r["due_on"] < today})
    return out


def all_revisits(db: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = db.execute("SELECT * FROM revisits WHERE user_id = ? ORDER BY CASE WHEN stage >= ? THEN 1 ELSE 0 END, due_on",
                      (user_id, MASTERED)).fetchall()
    return [{"key": r["item_key"], "title": r["title"], "question_id": r["question_id"], "problem_text": r["problem_text"],
             "stage": r["stage"], "due_on": r["due_on"], "started_on": r["started_on"], "mastered": r["stage"] >= MASTERED,
             "dates": [(date.fromisoformat(r["started_on"]) + timedelta(days=d)).isoformat() for d in REVISIT_DAYS]}
            for r in rows]


# ---------- mistakes ----------

def add_mistake(db: sqlite3.Connection, user_id: int, body: str, key: str | None = None, title: str | None = None,
                question_id: str | None = None) -> dict:
    body = " ".join(body.split())[:300]
    if len(body) < 3:
        raise ValueError("Write the mistake in a few words.")
    count = db.execute("SELECT COUNT(*) AS n FROM mistakes WHERE user_id = ?", (user_id,)).fetchone()["n"]
    if count >= MAX_MISTAKES:
        raise ValueError(f"Your notebook is full ({MAX_MISTAKES} mistakes). Delete a few old ones first.")
    stamp = now()
    cur = db.execute("INSERT INTO mistakes (user_id, item_key, title, question_id, body, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (user_id, key, (title or "").strip()[:120] or None, question_id, body, stamp))
    out = {"mistake": {"id": cur.lastrowid, "key": key, "title": title, "question_id": question_id, "body": body, "created_at": stamp},
           "xp_earned": 0, "leveled_up": False}
    reason = "mistake:" + (key or "day:" + xp.today().isoformat())
    if not db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, reason)).fetchone():
        before = xp.level_for(xp.total_xp(db, user_id))
        db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)", (user_id, XP_MISTAKE, reason, stamp))
        out["xp_earned"] = XP_MISTAKE
        out["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
    out["progress"] = xp.progress(db, user_id)
    return out


def delete_mistake(db: sqlite3.Connection, user_id: int, mistake_id: int) -> bool:
    return db.execute("DELETE FROM mistakes WHERE id = ? AND user_id = ?", (mistake_id, user_id)).rowcount > 0


def mistakes(db: sqlite3.Connection, user_id: int, key: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM mistakes WHERE user_id = ?", [user_id]
    if key:
        sql, args = sql + " AND item_key = ?", args + [key]
    rows = db.execute(sql + " ORDER BY id DESC LIMIT 300", args).fetchall()
    return [{"id": r["id"], "key": r["item_key"], "title": r["title"], "question_id": r["question_id"], "body": r["body"],
             "created_at": r["created_at"]} for r in rows]


# ---------- the notebook page ----------

def custom_pattern_id(name: str) -> str:
    """'Monotonic Stack' -> 'cu-monotonic-stack' (matches notes.valid_key)."""
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:56]
    return f"cu-{slug}" if slug else ""


def notebook(db: sqlite3.Connection, user_id: int) -> dict:
    """Patterns (our syllabus + the student's custom patterns + notes), mistakes, revisit plan."""
    mine = notes.get_many(db, user_id)
    topics: dict[str, list] = {}
    seen: set[str] = set()
    seen_names: set[str] = set()

    def add_pat(topic: str, pid: str, name: str) -> None:
        seen.add(pid)
        seen_names.add(name.strip().lower())
        topics.setdefault(topic, []).append({"id": pid, "name": name, "note": mine.get("p:" + pid, "")})

    for it in sheets.our_items():
        if it["pattern_id"] not in seen:
            add_pat(it["topic"], it["pattern_id"], it["pattern"])
    for t in sheets.list_patterns(db):                 # the revision problem list (DSA.md)
        for p in t["patterns"]:
            if p["id"] not in seen:
                add_pat(t["topic"], p["id"], p["name"])
    # Student's own custom problem patterns
    for r in db.execute("SELECT custom_json FROM user_problems WHERE user_id = ? AND problem_id IS NULL ORDER BY id", (user_id,)):
        card = json.loads(r["custom_json"] or "{}")
        pat = " ".join((card.get("pattern") or "").split())
        if not pat or pat.lower() in seen_names:
            continue
        pid = custom_pattern_id(pat)
        if pid and pid not in seen:
            add_pat(card.get("topic") or "My patterns", pid, pat)
    # Any custom pattern notes added directly in the Notebook (p:cu-...)
    for key in sorted(mine):
        if key.startswith("p:cu-"):
            pid = key[2:]
            if pid not in seen:
                name = pid[3:].replace("-", " ").title()
                add_pat("My patterns", pid, name)
    patterns = [{"topic": t, "patterns": ps} for t, ps in topics.items()]
    missed = [{"point": r["point"], "title": r["title"], "pattern": r["pattern"], "created_at": r["created_at"]}
              for r in db.execute("SELECT point, title, pattern, created_at FROM missed_points WHERE user_id = ? ORDER BY id DESC LIMIT 100",
                                  (user_id,))]
    return {"patterns": patterns, "pattern_notes": sum(1 for t in patterns for p in t["patterns"] if p["note"]),
            "mistakes": mistakes(db, user_id), "revisits": all_revisits(db, user_id), "missed": missed,
            "today": xp.today().isoformat()}
