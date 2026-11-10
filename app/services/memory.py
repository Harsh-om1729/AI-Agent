"""Revision-first DSA (DSA.md): "Solve anywhere, revise here."

A student adds a problem they solved somewhere else. It comes back for revision on a schedule:
  boxes 0-4  ->  next gap 1, 3, 7, 15, 30 days
  first rating: easy = box 1 (back in 3 days) · hints / struggled = box 0 (back tomorrow)
  after a revision: remembered = up one box · partly = same box · forgot = back to box 0
  daily cap (default 5), oldest due first · bulk tick spreads due days over the first 2 weeks
  never an empty Today page: if nothing is due, the problem closest to being forgotten
Memory status: in memory = box 2+ and not overdue · forgotten = box 0 after a fail · fading = the rest.
"""
import json
import random
import re
import sqlite3
import threading
import time as pytime
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urlsplit

from app import config
from app.db import is_postgres, now
from app.services import xp

GAPS = [1, 3, 7, 15, 30]
TOP_BOX = len(GAPS) - 1
FIRST_BOX = {"easy": 1, "hints": 0, "struggled": 0}
RESULTS = ("remembered", "partly", "forgot")
DEFAULT_CAP = 5
SPREAD_DAYS = 14
MIN_PER_PROBLEM = 2                     # time estimate on the Today page: ~2 minutes a revision
XP_WRITE = {"remembered": 5, "partly": 3, "forgot": 1}    # trying to recall is the habit, so even "forgot" earns
XP_RECALL = {"remembered": 3, "partly": 2, "forgot": 1}
XP_SELF = {"remembered": 1, "partly": 1, "forgot": 1}      # "mark yourself" (AI busy): nobody checks it, so a small reward
XP_ADD, XP_ADD_DAY_MAX = 2, 20


def _day_start_utc(day: date | None = None) -> str:
    """Midnight of an India day, as a UTC timestamp like our created_at columns (so 'today' means India's today)."""
    d = day or xp.today()
    return datetime.combine(d, time(0), tzinfo=xp.STUDENT_TZ).astimezone(timezone.utc).isoformat(timespec="seconds")


# ---------- our problem list ----------

_PG_CACHE_LOCK = threading.Lock()
_PG_PROBLEMS_CACHE: dict[str, tuple[float, list[dict], dict[str, dict]]] = {}
_PG_PROBLEMS_TTL = 60.0


def _load_checked_problems(db: sqlite3.Connection) -> tuple[list[dict], dict[str, dict]]:
    """Return (ordered list-rows, id -> full data dict) for all checked problems.
    Cached for 60 s on Postgres to avoid re-fetching static problem JSONs on every request.
    """
    use_cache = is_postgres(db)
    cache_key = (config.database_url() or "") if use_cache else ""
    if use_cache:
        with _PG_CACHE_LOCK:
            hit = _PG_PROBLEMS_CACHE.get(cache_key)
            if hit and pytime.monotonic() - hit[0] < _PG_PROBLEMS_TTL:
                return hit[1], hit[2]

    rows = db.execute(
        "SELECT id, title, link, topic, pattern, difficulty, data_json FROM problems WHERE checked = 1 ORDER BY order_no, title"
    ).fetchall()
    ordered = [
        {"id": r["id"], "title": r["title"], "link": r["link"], "topic": r["topic"],
         "pattern": r["pattern"], "difficulty": r["difficulty"]}
        for r in rows
    ]
    by_id = {r["id"]: json.loads(r["data_json"]) for r in rows}
    if use_cache:
        with _PG_CACHE_LOCK:
            _PG_PROBLEMS_CACHE[cache_key] = (pytime.monotonic(), ordered, by_id)
    return ordered, by_id


def problem(db: sqlite3.Connection, problem_id: str) -> dict | None:
    return _load_checked_problems(db)[1].get(problem_id)


def search(db: sqlite3.Connection, q: str = "", user_id: int | None = None, limit: int = 300) -> list[dict]:
    words = [w for w in q.lower().split() if w][:5]
    ordered, _ = _load_checked_problems(db)
    if words:
        rows = [
            dict(r) for r in ordered
            if all(w in r["title"].lower() or w in r["topic"].lower() or w in r["pattern"].lower() for w in words)
        ][:limit]
    else:
        rows = [dict(r) for r in ordered[:limit]]
    mine = set()
    if user_id:
        mine = {r["problem_id"] for r in db.execute(
            "SELECT problem_id FROM user_problems WHERE user_id = ? AND problem_id IS NOT NULL", (user_id,))}
    for r in rows:
        r["added"] = r["id"] in mine
    return rows


# ---------- adding problems ----------

def _due(day: date, box: int) -> str:
    return (day + timedelta(days=GAPS[box])).isoformat()


def _add_xp(db: sqlite3.Connection, user_id: int, key: str) -> int:
    """+2 XP per problem added, max 20 XP a day (so a bulk tick can't farm XP)."""
    day = _day_start_utc()
    if db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, f"add:{key}")).fetchone():
        return 0
    got = db.execute("SELECT COALESCE(SUM(amount), 0) AS s FROM xp_events WHERE user_id = ? AND reason LIKE 'add:%' AND created_at >= ?",
                     (user_id, day)).fetchone()["s"]
    if got >= XP_ADD_DAY_MAX:
        return 0
    db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)", (user_id, XP_ADD, f"add:{key}", now()))
    return XP_ADD


def add(db: sqlite3.Connection, user_id: int, problem_id: str, rating: str) -> dict:
    """'I solved this' + a rating. Adding it again changes nothing (their box and next day stay) and says 'already'."""
    if rating not in FIRST_BOX:
        raise ValueError("Pick easy, hints or struggled.")
    if not problem(db, problem_id):
        raise LookupError("We don't have that problem yet.")
    up = db.execute("SELECT id, due_on FROM user_problems WHERE user_id = ? AND problem_id = ?", (user_id, problem_id)).fetchone()
    if up:
        return {"id": up["id"], "due_on": up["due_on"], "xp_earned": 0, "already": True}
    box, day = FIRST_BOX[rating], xp.today()
    cur = db.execute("INSERT INTO user_problems (user_id, problem_id, box, due_on, first_rating, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (user_id, problem_id, box, _due(day, box), rating, now()))
    return {"id": cur.lastrowid, "due_on": _due(day, box), "xp_earned": _add_xp(db, user_id, problem_id)}


def link_key(link: str) -> str:
    """Two spellings of the same link -> the same key, so we can spot a problem added twice.
    'https://www.LeetCode.com/problems/two-sum/description/?x=1' -> 'leetcode.com/problems/two-sum'."""
    u = urlsplit((link or "").strip().lower())
    host = u.netloc.removeprefix("www.")
    parts = [p for p in u.path.split("/") if p]
    if host == "leetcode.com" and len(parts) >= 2 and parts[0] == "problems":
        parts = parts[:2]                              # drop /description, /submissions/..., /editorial
    return host + "/" + "/".join(parts)


def title_key(title: str) -> str:
    """'1. Implement Trie (Prefix Tree)' -> 'implement trie prefix tree'. Numbers like 'II' stay,
    so 'Two Sum' and 'Two Sum II' are NOT the same."""
    words = re.sub(r"[^a-z0-9]+", " ", (title or "").lower().replace("&", " and ")).split()
    if words and words[0].isdigit():                   # LeetCode's '1. Two Sum'
        words = words[1:]
    return " ".join(words)


def find_existing(db: sqlite3.Connection, user_id: int, link: str, title: str = "") -> dict | None:
    """Before adding a custom problem: is it already theirs, or one of OUR list problems?
    Same link = sure ('by': 'link'). Same title but another link (e.g. GFG vs LeetCode) = maybe ('by': 'title'),
    the student decides. Returns {'already': True, id, due_on, title, link, by} | {'in_list': True, problem_id, title, link, by} | None."""
    ours, _ = _load_checked_problems(db)
    mine_by_pid = {r["problem_id"]: r for r in db.execute(
        "SELECT id, problem_id, due_on FROM user_problems WHERE user_id = ? AND problem_id IS NOT NULL", (user_id,))}
    theirs = [{"id": r["id"], "due_on": r["due_on"], **json.loads(r["custom_json"] or "{}")}
              for r in db.execute("SELECT id, due_on, custom_json FROM user_problems WHERE user_id = ? AND problem_id IS NULL", (user_id,))]

    def hit(key_of, value, by):
        if not value:
            return None
        for p in ours:
            if key_of(p[by]) == value:
                up = mine_by_pid.get(p["id"])
                if up:
                    return {"already": True, "id": up["id"], "due_on": up["due_on"], "title": p["title"], "link": p["link"]}
                return {"in_list": True, "problem_id": p["id"], "title": p["title"], "link": p["link"]}
        for c in theirs:
            if key_of(c.get(by, "")) == value:
                return {"already": True, "id": c["id"], "due_on": c["due_on"], "title": c.get("title", ""), "link": c.get("link", "")}
        return None

    for key_of, value, by in ((link_key, link_key(link), "link"), (title_key, title_key(title), "title")):
        found = hit(key_of, value, by)
        if found:
            return {**found, "by": by}
    return None


def bulk_add(db: sqlite3.Connection, user_id: int, problem_ids: list[str], start: date | None = None) -> dict:
    """First-day checklist: everything they already solved. Due days are spread over the next 2 weeks,
    so nobody opens the site to 80 due problems. Problems already added are left alone."""
    start = start or xp.today()
    have = {r["problem_id"] for r in db.execute("SELECT problem_id FROM user_problems WHERE user_id = ?", (user_id,))}
    known = {r["id"] for r in db.execute("SELECT id FROM problems WHERE checked = 1")}
    new = [p for p in dict.fromkeys(problem_ids) if p in known and p not in have]
    n, earned = len(new), 0
    for i, pid in enumerate(new):
        day = start + timedelta(days=1 + i * SPREAD_DAYS // max(n, 1))
        db.execute("INSERT INTO user_problems (user_id, problem_id, box, due_on, first_rating, created_at) VALUES (?, ?, 1, ?, 'easy', ?)",
                   (user_id, pid, day.isoformat(), now()))
        earned += _add_xp(db, user_id, pid)
    return {"added": n, "skipped": len(problem_ids) - n, "xp_earned": earned}


def add_custom(db: sqlite3.Connection, user_id: int, card: dict, rating: str) -> dict:
    """A problem not in our list: private to this student, marked 'not checked by us'."""
    if rating not in FIRST_BOX:
        raise ValueError("Pick easy, hints or struggled.")
    box, day = FIRST_BOX[rating], xp.today()
    cur = db.execute("INSERT INTO user_problems (user_id, problem_id, custom_json, box, due_on, first_rating, created_at)"
                     " VALUES (?, NULL, ?, ?, ?, ?, ?)", (user_id, json.dumps(card, ensure_ascii=False), box, _due(day, box), rating, now()))
    return {"id": cur.lastrowid, "due_on": _due(day, box), "xp_earned": _add_xp(db, user_id, f"c{cur.lastrowid}")}


def clean_topic(topic: str) -> str:
    """A topic the student typed: one line, max 40 chars, 'Other' when empty."""
    return " ".join((topic or "").split())[:40] or "Other"


def clean_pattern(pattern: str) -> str:
    """A pattern the student typed: one line, max 50 chars, '' when empty."""
    return " ".join((pattern or "").split())[:50]


def set_topic(db: sqlite3.Connection, user_id: int, up_id: int, topic: str) -> str | None:
    """Custom problems only. Returns the saved topic, or None if it is not their custom problem."""
    row = db.execute("SELECT custom_json FROM user_problems WHERE id = ? AND user_id = ? AND problem_id IS NULL",
                     (up_id, user_id)).fetchone()
    if not row:
        return None
    card = json.loads(row["custom_json"] or "{}")
    card["topic"] = clean_topic(topic)
    db.execute("UPDATE user_problems SET custom_json = ? WHERE id = ?", (json.dumps(card, ensure_ascii=False), up_id))
    return card["topic"]


def remove(db: sqlite3.Connection, user_id: int, up_id: int) -> bool:
    return db.execute("DELETE FROM user_problems WHERE id = ? AND user_id = ?", (up_id, user_id)).rowcount > 0


# ---------- one of my problems ----------

def card_of(db: sqlite3.Connection, row: sqlite3.Row | dict, problems_by_id: dict[str, dict] | None = None) -> dict:
    """What a revision needs, for a listed problem or a custom one."""
    row = dict(row)
    if row["problem_id"]:
        p = (problems_by_id.get(row["problem_id"]) if problems_by_id is not None else problem(db, row["problem_id"])) or {
            "id": row["problem_id"], "title": row["problem_id"], "link": "", "topic": "", "pattern": "",
            "difficulty": "", "summary": "", "key_points": [], "recall": {},
        }
        custom = False
    else:
        p = json.loads(row["custom_json"] or "{}")
        custom = True
    status = memory_status(row)
    return {"id": row["id"], "problem_id": row["problem_id"], "title": p.get("title", ""), "link": p.get("link", ""),
            "topic": p.get("topic", "") or "My problems", "pattern": p.get("pattern", ""), "difficulty": p.get("difficulty", ""),
            "summary": p.get("summary", ""), "key_points": p.get("key_points", []), "recall": p.get("recall", {}),
            "custom": custom, "box": row["box"], "due_on": row["due_on"], "status": row["status"], "reviews": row["reviews"],
            "memory": status}


def mine(db: sqlite3.Connection, user_id: int, up_id: int) -> dict | None:
    r = db.execute("SELECT * FROM user_problems WHERE id = ? AND user_id = ?", (up_id, user_id)).fetchone()
    return card_of(db, r) if r else None


def memory_status(row: dict, today: date | None = None) -> str:
    today_s = (today or xp.today()).isoformat()
    if row["box"] == 0 and row["status"] == "forgot":
        return "forgotten"
    if row["box"] >= 2 and row["due_on"] >= today_s:
        return "in_memory"
    return "fading"


def my_list(db: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = db.execute("SELECT * FROM user_problems WHERE user_id = ? ORDER BY due_on, id", (user_id,)).fetchall()
    _, by_id = _load_checked_problems(db)
    out = []
    for r in rows:
        c = card_of(db, r, by_id)
        out.append({k: c[k] for k in ("id", "problem_id", "title", "link", "topic", "pattern", "difficulty", "custom", "box", "due_on",
                                      "status", "reviews", "memory")})
    return out


# ---------- settings ----------

def settings(db: sqlite3.Connection, user_id: int) -> dict:
    r = db.execute("SELECT daily_cap, remind_hour FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    return dict(r) if r else {"daily_cap": DEFAULT_CAP, "remind_hour": None}


def save_settings(db: sqlite3.Connection, user_id: int, daily_cap: int, remind_hour: int | None) -> dict:
    db.execute("INSERT INTO user_settings (user_id, daily_cap, remind_hour, updated_at) VALUES (?, ?, ?, ?)"
               " ON CONFLICT(user_id) DO UPDATE SET daily_cap = excluded.daily_cap, remind_hour = excluded.remind_hour,"
               " updated_at = excluded.updated_at", (user_id, daily_cap, remind_hour, now()))
    return settings(db, user_id)


# ---------- the Today page ----------

def today_page(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict:
    on = on or xp.today()
    day = on.isoformat()
    cap = settings(db, user_id)["daily_cap"]
    done_ids = {r["up_id"] for r in db.execute("SELECT DISTINCT up_id FROM memory_reviews WHERE user_id = ? AND day = ?", (user_id, day))}
    left = max(0, cap - len(done_ids))
    due_rows = db.execute("SELECT * FROM user_problems WHERE user_id = ? AND due_on <= ? ORDER BY due_on, box, id", (user_id, day)).fetchall()
    due_all = [r for r in due_rows if r["id"] not in done_ids]
    _, by_id = _load_checked_problems(db)
    due = [card_of(db, r, by_id) for r in due_all[:left]]
    total = db.execute("SELECT COUNT(*) AS n FROM user_problems WHERE user_id = ?", (user_id,)).fetchone()["n"]
    bonus = None
    if not due and total and not done_ids:
        # never empty: the problem closest to being forgotten (lowest box, soonest due)
        r = db.execute("SELECT * FROM user_problems WHERE user_id = ? ORDER BY box, due_on, id LIMIT 1", (user_id,)).fetchone()
        bonus = card_of(db, r, by_id) if r else None
    nxt = db.execute("SELECT due_on, COUNT(*) AS n FROM user_problems WHERE user_id = ? AND due_on > ? GROUP BY due_on ORDER BY due_on LIMIT 1",
                     (user_id, day)).fetchone()
    return {"day": day, "due": [_brief(c) for c in due], "minutes": len(due) * MIN_PER_PROBLEM, "done_today": len(done_ids),
            "cap": cap, "waiting": max(0, len(due_all) - len(due)), "bonus": _brief(bonus) if bonus else None, "total": total,
            "next": {"day": nxt["due_on"], "count": nxt["n"]} if nxt else None}


def _brief(c: dict) -> dict:
    return {k: c[k] for k in ("id", "title", "link", "topic", "pattern", "difficulty", "custom", "box", "due_on", "status", "memory")}


# ---------- revising ----------

def apply_result(db: sqlite3.Connection, user_id: int, up_id: int, result: str, mode: str, on: date | None = None) -> dict:
    """Move the problem to its next box and due day, log it, give XP once a day per problem, count the streak."""
    if result not in RESULTS:
        raise ValueError("bad result")
    on = on or xp.today()
    row = db.execute("SELECT * FROM user_problems WHERE id = ? AND user_id = ?", (up_id, user_id)).fetchone()
    if not row:
        raise LookupError("Not one of your problems.")
    before = row["box"]
    after = min(before + 1, TOP_BOX) if result == "remembered" else before if result == "partly" else 0
    due = _due(on, after)
    db.execute("UPDATE user_problems SET box = ?, due_on = ?, status = ?, reviews = reviews + 1, last_review = ? WHERE id = ?",
               (after, due, result, now(), up_id))
    db.execute("INSERT INTO memory_reviews (user_id, up_id, mode, result, box_before, box_after, day, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
               (user_id, up_id, mode, result, before, after, on.isoformat(), now()))
    earned, leveled = 0, False
    reason = f"mem:{on.isoformat()}:{up_id}"
    if not db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, reason)).fetchone():
        lvl = xp.level_for(xp.total_xp(db, user_id))
        earned = {"write": XP_WRITE, "recall": XP_RECALL}.get(mode, XP_SELF)[result]
        db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)", (user_id, earned, reason, now()))
        leveled = xp.level_for(xp.total_xp(db, user_id)) > lvl
    xp.bump_streak(db, user_id, on)
    return {"box_before": before, "box_after": after, "due_on": due, "days": GAPS[after], "xp_earned": earned, "leveled_up": leveled,
            "progress": xp.progress(db, user_id)}


def recall_quiz(card: dict, seed: int | None = None) -> dict | None:
    """30-second recall: pick the pattern and the time complexity. Options are shuffled; answers stay on the server."""
    r = card.get("recall") or {}
    po, co = list(r.get("pattern_options") or []), list(r.get("complexity_options") or [])
    if len(po) < 2 or len(co) < 2:
        return None
    rng = random.Random(seed if seed is not None else card["id"])
    rng.shuffle(po)
    rng.shuffle(co)
    return {"title": card["title"], "pattern_options": po, "complexity_options": co}


def grade_recall(card: dict, pattern: str, complexity: str) -> dict:
    r = card.get("recall") or {}
    want_p = (card.get("pattern") or "").strip().lower()
    want_c = (r.get("complexity") or "").replace(" ", "").lower()
    p_ok = pattern.strip().lower() == want_p
    c_ok = complexity.replace(" ", "").lower() == want_c
    result = "remembered" if p_ok and c_ok else "partly" if p_ok or c_ok else "forgot"
    return {"result": result, "pattern_ok": p_ok, "complexity_ok": c_ok, "pattern": card.get("pattern"), "complexity": r.get("complexity")}


# ---------- memory dashboard ----------

def dashboard(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict:
    on = on or xp.today()
    rows = [dict(r) for r in db.execute("SELECT * FROM user_problems WHERE user_id = ?", (user_id,))]
    _, by_id = _load_checked_problems(db)
    rows_by_id = {x["id"]: x for x in rows}
    counts = {"in_memory": 0, "fading": 0, "forgotten": 0}
    weak: dict[str, dict] = {}
    for r in rows:
        st = memory_status(r, on)
        counts[st] += 1
        if st != "in_memory":
            c = card_of(db, r, by_id)
            pat = c["pattern"] or "Other"
            w = weak.setdefault(pat, {"pattern": pat, "fading": 0, "forgotten": 0, "titles": []})
            w[st] += 1
            w["titles"].append(c["title"])
    forgot_by: dict[str, int] = {}
    for r in db.execute("SELECT up_id FROM memory_reviews WHERE user_id = ? AND result = 'forgot'", (user_id,)):
        up = rows_by_id.get(r["up_id"])
        if up:
            pat = card_of(db, up, by_id)["pattern"] or "Other"
            forgot_by[pat] = forgot_by.get(pat, 0) + 1
    for pat, n in forgot_by.items():
        weak.setdefault(pat, {"pattern": pat, "fading": 0, "forgotten": 0, "titles": []})["forgot_times"] = n
    # "you keep forgetting" = a real miss (forgotten now, or forgot before) — never just "new and not revised yet"
    weak_list = sorted((w for w in weak.values() if w["forgotten"] or w.get("forgot_times")),
                       key=lambda w: -(w["forgotten"] * 2 + w["fading"] + w.get("forgot_times", 0)))[:3]
    week_start = (on - timedelta(days=6)).isoformat()
    wk = db.execute("SELECT result, COUNT(*) AS n FROM memory_reviews WHERE user_id = ? AND day >= ? GROUP BY result",
                    (user_id, week_start)).fetchall()
    by = {r["result"]: r["n"] for r in wk}
    revised = sum(by.values())
    days = {r["day"]: r["n"] for r in db.execute(
        "SELECT day, COUNT(*) AS n FROM memory_reviews WHERE user_id = ? AND day >= ? GROUP BY day", (user_id, week_start))}
    last7 = [{"day": (on - timedelta(days=i)).isoformat(), "label": (on - timedelta(days=i)).strftime("%a")[:2],
              "count": days.get((on - timedelta(days=i)).isoformat(), 0)} for i in range(6, -1, -1)]
    return {"total": len(rows), **counts, "weak": weak_list, "streak": xp.streak_info(db, user_id),
            "week": {"revised": revised, "remembered_pct": round(100 * by.get("remembered", 0) / revised) if revised else None,
                     "last7": last7},
            "boxes": [sum(1 for r in rows if r["box"] == b) for b in range(len(GAPS))]}


# ---------- reminder text (the daily reminder names a real problem) ----------

def reminder(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict | None:
    t = today_page(db, user_id, on)
    if t["due"]:
        first, n = t["due"][0], len(t["due"])
        return {"title": f"Do you still remember {first['title']}?",
                "body": f"{n} problem{'s' if n > 1 else ''} due today, about {t['minutes']} minutes."}
    if t["bonus"]:
        return {"title": f"Do you still remember {t['bonus']['title']}?", "body": "Nothing due. One quick check keeps it fresh."}
    return None


def report(db: sqlite3.Connection, user_id: int, problem_id: str, body: str) -> int:
    day = _day_start_utc()
    n = db.execute("SELECT COUNT(*) AS n FROM reports WHERE user_id = ? AND created_at >= ?", (user_id, day)).fetchone()["n"]
    if n >= 10:
        raise PermissionError("Thanks! You've sent 10 reports today. We'll read them first.")
    return db.execute("INSERT INTO reports (user_id, problem_id, body, created_at) VALUES (?, ?, ?, ?)",
                      (user_id, problem_id, " ".join(body.split())[:500], now())).lastrowid
