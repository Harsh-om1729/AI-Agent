"""Sheet Tracker: tick off problems in OUR sheet or in "My Sheet" (the student's own LeetCode links).

Data rules: My Sheet stores only title, topic, difficulty and the link. We never fetch or copy
problem statements; the title is made from the link itself (two-sum -> "Two Sum").
"""
import json
import re
import sqlite3
from datetime import datetime, time, timezone
from functools import lru_cache
from urllib.parse import urlparse

from app import config
from app.db import now
from app.services import bank, notes, xp

STATUSES = ("todo", "done", "revise")
DIFFICULTIES = ("Easy", "Medium", "Hard", "")
XP_TICK = 5               # first time an item is marked Done
XP_TICKS_PER_DAY = 10     # max rewarded ticks per day, so ticking isn't a free XP machine
MAX_ITEMS = 300           # My Sheet size per student
MAX_NOTE = notes.MAX_NOTE

_SLUG = re.compile(r"^/problems/([a-z0-9][a-z0-9-]{0,99})(?:/.*)?$")
_LINKS = re.compile(r"https?://[^\s,;<>\"']+")


# ---------- our sheet = data/syllabus.json (our own titles, difficulty, LeetCode link) ----------

@lru_cache(maxsize=4)
def _syllabus(mtime: float) -> dict:
    return json.loads((config.DATA_DIR / "syllabus.json").read_text(encoding="utf-8"))


def syllabus() -> dict:
    path = config.DATA_DIR / "syllabus.json"
    return _syllabus(path.stat().st_mtime)


def our_items() -> list[dict]:
    """Every idea in the syllabus, in order, as sheet rows."""
    out = []
    for t in syllabus()["topics"]:
        for p in t["patterns"]:
            for f in p["families"]:
                for q in f["questions"]:
                    out.append({"key": "q:" + q["id"], "id": q["id"], "topic": t["name"], "pattern": p["name"], "pattern_id": p["id"],
                                "idea": q.get("idea", ""),
                                "title": q["title"], "difficulty": q["difficulty"], "url": q.get("leetcode", "")})
    return out


def our_item(question_id: str) -> dict | None:
    return next((it for it in our_items() if it["id"] == question_id), None)


def pattern_ids() -> dict[str, str]:
    """pattern id -> pattern name."""
    return {p["id"]: p["name"] for t in syllabus()["topics"] for p in t["patterns"]}


def topic_names() -> list[str]:
    return [t["name"] for t in syllabus()["topics"]]


# ---------- My Sheet: parse pasted links ----------

def parse_leetcode(url: str) -> tuple[str, str] | None:
    """'https://leetcode.com/problems/two-sum/description/' -> ('https://leetcode.com/problems/two-sum/', 'Two Sum')."""
    try:
        u = urlparse(url.strip().rstrip(".)"))
    except ValueError:
        return None
    if u.scheme not in ("http", "https") or u.hostname not in ("leetcode.com", "www.leetcode.com"):
        return None
    m = _SLUG.match(u.path)
    if not m:
        return None
    slug = m.group(1).strip("-")
    title = " ".join(w if w.isdigit() else w.capitalize() for w in slug.split("-") if w)
    return f"https://leetcode.com/problems/{slug}/", title


def add_links(db: sqlite3.Connection, user_id: int, text: str, topic: str, difficulty: str) -> dict:
    """Add every LeetCode problem link found in `text`. Returns counts so the page can say what happened."""
    found, bad = [], 0
    for raw in _LINKS.findall(text):
        parsed = parse_leetcode(raw)
        if parsed:
            found.append(parsed)
        else:
            bad += 1
    have = db.execute("SELECT COUNT(*) AS n FROM sheet_items WHERE user_id = ?", (user_id,)).fetchone()["n"]
    added = dupes = 0
    seen = set()
    for url, title in found:
        if url in seen:
            dupes += 1
            continue
        seen.add(url)
        if have + added >= MAX_ITEMS:
            break
        cur = db.execute("INSERT OR IGNORE INTO sheet_items (user_id, title, topic, difficulty, url, created_at)"
                         " VALUES (?, ?, ?, ?, ?, ?)", (user_id, title, topic, difficulty, url, now()))
        if cur.rowcount:
            added += 1
        else:
            dupes += 1
    return {"added": added, "already_there": dupes, "not_leetcode": bad, "full": have + added >= MAX_ITEMS}


def remove_item(db: sqlite3.Connection, user_id: int, item_id: int) -> bool:
    cur = db.execute("DELETE FROM sheet_items WHERE id = ? AND user_id = ?", (item_id, user_id))
    for table, col in (("sheet_progress", "item_key"), ("notes", "note_key"), ("recall", "item_key")):
        db.execute(f"DELETE FROM {table} WHERE user_id = ? AND {col} = ?", (user_id, f"m:{item_id}"))
    return cur.rowcount > 0


# ---------- reading a sheet ----------

def _progress(db: sqlite3.Connection, user_id: int | None) -> dict[str, sqlite3.Row]:
    if not user_id:
        return {}
    rows = db.execute("SELECT item_key, status FROM sheet_progress WHERE user_id = ?", (user_id,))
    return {r["item_key"]: r for r in rows}


def _group(items: list[dict]) -> dict:
    topics: dict[str, dict] = {}
    for it in items:
        t = topics.setdefault(it["topic"], {"name": it["topic"], "items": []})
        t["items"].append(it)
    out = []
    for t in topics.values():
        t["done"] = sum(i["status"] == "done" for i in t["items"])
        t["total"] = len(t["items"])
        out.append(t)
    return {"topics": out, "done": sum(t["done"] for t in out), "total": sum(t["total"] for t in out),
            "revise": sum(i["status"] == "revise" for i in items)}


def our_sheet(db: sqlite3.Connection, user_id: int | None) -> dict:
    """Our sheet. A question solved on our site counts as Done unless the student changed it."""
    prog = _progress(db, user_id)
    note = notes.get_many(db, user_id)
    solved = bank._statuses(db, user_id)
    ready = {r["id"] for r in db.execute("SELECT id FROM questions WHERE checked = 1")}
    items = []
    for it in our_items():
        p = prog.get(it["key"])
        auto = p is None and solved.get(it["id"]) in ("solved", "accepted")
        items.append({**{k: it[k] for k in ("key", "title", "difficulty", "url", "pattern", "topic")},
                      "status": p["status"] if p else ("done" if auto else "todo"), "auto": auto,
                      "note": note.get(it["key"], ""), "question_id": it["id"] if it["id"] in ready else None})
    return {"name": "ours", **_group(items)}


def my_sheet(db: sqlite3.Connection, user_id: int) -> dict:
    prog = _progress(db, user_id)
    note = notes.get_many(db, user_id)
    rows = db.execute("SELECT id, title, topic, difficulty, url FROM sheet_items WHERE user_id = ? ORDER BY id", (user_id,))
    order = {name: n for n, name in enumerate(topic_names())}
    items = []
    for r in rows:
        key = f"m:{r['id']}"
        p = prog.get(key)
        items.append({"key": key, "id": r["id"], "title": r["title"], "topic": r["topic"], "difficulty": r["difficulty"],
                      "url": r["url"], "status": p["status"] if p else "todo", "auto": False, "note": note.get(key, "")})
    items.sort(key=lambda i: order.get(i["topic"], len(order)))   # our topic order first, the rest after (stable)
    return {"name": "mine", **_group(items), "topic_choices": topic_names() + ["Other"], "max_items": MAX_ITEMS}


# ---------- ticking ----------

def valid_key(db: sqlite3.Connection, user_id: int, key: str) -> bool:
    if key.startswith("q:"):
        return any(it["key"] == key for it in our_items())
    if key.startswith("m:") and key[2:].isdigit():
        return db.execute("SELECT 1 FROM sheet_items WHERE id = ? AND user_id = ?", (int(key[2:]), user_id)).fetchone() is not None
    return False


def _ticks_today(db: sqlite3.Connection, user_id: int) -> int:
    """Rewarded ticks since midnight India time."""
    start = datetime.combine(xp.today(), time(0), tzinfo=xp.STUDENT_TZ).astimezone(timezone.utc)
    return db.execute("SELECT COUNT(*) AS n FROM xp_events WHERE user_id = ? AND reason LIKE 'sheet:%' AND created_at >= ?",
                      (user_id, start.isoformat(timespec="seconds"))).fetchone()["n"]


def set_progress(db: sqlite3.Connection, user_id: int, key: str, status: str | None, note: str | None) -> dict:
    """Save status and/or note. First Done on an item = +5 XP (max 10 a day) and counts for the streak."""
    old = db.execute("SELECT status FROM sheet_progress WHERE user_id = ? AND item_key = ?", (user_id, key)).fetchone()
    new_status = status or (old["status"] if old else None)
    if new_status:      # a note alone doesn't create a status row (keeps "solved here" automatic)
        db.execute("INSERT INTO sheet_progress (user_id, item_key, status, updated_at) VALUES (?, ?, ?, ?)"
                   " ON CONFLICT(user_id, item_key) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at",
                   (user_id, key, new_status, now()))
    new_note = notes.save(db, user_id, key, note) if note is not None else notes.get(db, user_id, key)
    if not new_status:
        auto = key.startswith("q:") and bank._statuses(db, user_id).get(key[2:]) in ("solved", "accepted")
        new_status = "done" if auto else "todo"
    reward = {"status": new_status, "note": new_note, "xp_earned": 0, "leveled_up": False, "streak_grew": False, "capped": False}
    if status == "done":
        first = not db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, "sheet:" + key)).fetchone()
        solved_here = key.startswith("q:") and bank._statuses(db, user_id).get(key[2:]) in ("solved", "accepted")
        if first and not solved_here:      # solving it on our site already gave XP
            if _ticks_today(db, user_id) >= XP_TICKS_PER_DAY:
                reward["capped"] = True
            else:
                before = xp.level_for(xp.total_xp(db, user_id))
                db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
                           (user_id, XP_TICK, "sheet:" + key, now()))
                reward["xp_earned"] = XP_TICK
                reward["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
        reward["streak_grew"] = xp.bump_streak(db, user_id)
    reward["progress"] = xp.progress(db, user_id)
    return reward
