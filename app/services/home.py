"""Home screen data: time spent, progress report, today's mission, module votes.

All "days" are India time (same as streaks in xp.py).
attempts.created_at is UTC, so SQL shifts it by +330 minutes (5h 30m) to get the India date.
"""
import sqlite3
from datetime import date, timedelta

<<<<<<< HEAD
from app.db import ist_day_expr, least_fn, now
from app.services import bank, memory, method, revision, xp
=======
from app.services import bank, xp
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

MAX_PING_SECONDS = 60          # the page pings every 30 s; never trust more than 60 s per ping
MAX_DAY_SECONDS = 16 * 3600    # nobody studies more than 16 hours a day
MODULES = ("aptitude", "core_cs", "interview", "project")
<<<<<<< HEAD
=======
IST_DAY = "date(created_at, '+330 minutes')"
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


def log_time(db: sqlite3.Connection, user_id: int, seconds: int, on: date | None = None) -> int:
    """Add active study time for today. Returns today's total seconds."""
    on = on or xp.today()
    seconds = max(0, min(int(seconds), MAX_PING_SECONDS))
    db.execute(
        "INSERT INTO time_log (user_id, day, seconds) VALUES (?, ?, ?)"
<<<<<<< HEAD
        f" ON CONFLICT(user_id, day) DO UPDATE SET seconds = {least_fn(db)}(?, time_log.seconds + excluded.seconds)",
=======
        " ON CONFLICT(user_id, day) DO UPDATE SET seconds = MIN(?, time_log.seconds + excluded.seconds)",
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        (user_id, on.isoformat(), seconds, MAX_DAY_SECONDS),
    )
    return db.execute("SELECT seconds FROM time_log WHERE user_id = ? AND day = ?", (user_id, on.isoformat())).fetchone()["seconds"]


def progress_report(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict:
    on = on or xp.today()
    days = [on - timedelta(days=k) for k in range(6, -1, -1)]          # oldest -> today
    rows = db.execute(
        "SELECT day, seconds FROM time_log WHERE user_id = ? AND day >= ?", (user_id, days[0].isoformat())
    ).fetchall()
    secs = {r["day"]: r["seconds"] for r in rows}
<<<<<<< HEAD
    ist_day = ist_day_expr(db, "created_at")
    solved = db.execute(
        f"SELECT {ist_day} AS d, COUNT(*) AS n FROM attempts WHERE user_id = ? AND {ist_day} >= ? GROUP BY d",
=======
    solved = db.execute(
        f"SELECT {IST_DAY} AS d, COUNT(*) AS n FROM attempts WHERE user_id = ? AND {IST_DAY} >= ? GROUP BY d",
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        (user_id, days[0].isoformat()),
    ).fetchall()
    solved_by_day = {r["d"]: r["n"] for r in solved}
    last7 = [
        {"day": d.isoformat(), "label": d.strftime("%a")[:2], "minutes": round(secs.get(d.isoformat(), 0) / 60),
         "solved": solved_by_day.get(d.isoformat(), 0)}
        for d in days
    ]
    base = xp.progress(db, user_id)
    return {
        "today_minutes": last7[-1]["minutes"],
        "week_minutes": sum(d["minutes"] for d in last7),
        "last7": last7,
        "solved_total": base["solved"],
        "solved_week": sum(d["solved"] for d in last7),
        "solved_today": last7[-1]["solved"],
        "xp": base["xp"], "level": base["level"],
        "level_start": base["level_start"], "next_level_at": base["next_level_at"],
        "streak": base["streak"],
    }


def today_mission(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict:
<<<<<<< HEAD
    """Revisits + 1 new problem + recall quiz.

    - revisit = problems the student marked 😓 Hard, due today (1, 3, 7 days later). Done = solved again today.
    - revise  = only to fill up to 2 revision tasks: problems solved before today, least recently practised first.
    """
    on = on or xp.today()
    today = on.isoformat()
    ist_day = ist_day_expr(db, "created_at")
    # prev_day = last practice BEFORE today, so the list stays the same all day (done ones get a tick).
    rows = db.execute(
        f"SELECT title, MAX(problem_text) AS problem_text, MAX(question_id) AS question_id, MIN({ist_day}) AS first_day,"
        f" MAX(CASE WHEN {ist_day} < ? THEN {ist_day} END) AS prev_day,"
        f" MAX(CASE WHEN {ist_day} = ? THEN 1 ELSE 0 END) AS done_today"
=======
    """2 revisions + 1 new problem.

    Simple version until the question bank and revision engine (Week 4) exist:
    - revise = problems solved before today, least recently practised first.
    - done   = solved again today.
    """
    on = on or xp.today()
    today = on.isoformat()
    # prev_day = last practice BEFORE today, so the list stays the same all day (done ones get a tick).
    rows = db.execute(
        f"SELECT title, MAX(problem_text) AS problem_text, MAX(question_id) AS question_id, MIN({IST_DAY}) AS first_day,"
        f" MAX(CASE WHEN {IST_DAY} < ? THEN {IST_DAY} END) AS prev_day,"
        f" MAX({IST_DAY} = ?) AS done_today"
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        " FROM attempts WHERE user_id = ? GROUP BY title",
        (today, today, user_id),
    ).fetchall()
    old = sorted((r for r in rows if r["prev_day"]), key=lambda r: r["prev_day"])
    tasks = []
<<<<<<< HEAD
    # 🔁 revision-first DSA (DSA.md): the problems due today come first
    mem = memory.today_page(db, user_id, on)
    if not mem["total"]:
        tasks.append({"kind": "memory", "title": "Tick the problems you already solved", "done": False,
                      "why": "1 minute · they come back right before you forget them"})
    elif mem["due"]:
        n = len(mem["due"])
        tasks.append({"kind": "memory", "title": f"Revise {n} problem{'s' if n > 1 else ''}", "done": False,
                      "why": f"About {mem['minutes']} minutes · first: {mem['due'][0]['title']}"})
    elif mem["done_today"]:
        tasks.append({"kind": "memory", "title": "Revisions", "done": True, "why": f"{mem['done_today']} revised today ✓"})
    revisits = method.for_mission(db, user_id, on)
    for v in revisits:
        tasks.append({
            "kind": "revisit", "title": v["title"], "problem_text": v["problem_text"], "question_id": v["question_id"],
            "done": v["done"],
            "why": (f"Revisit {v['n']} of 3 done ✓" if v["done"]
                    else f"Day {v['day']} revisit ({v['n']} of 3){' · a bit late' if v['late'] else ''}. Solve it without looking!"),
        })
    planned = {v["title"] for v in revisits}
    old = [r for r in old if r["title"] not in planned]
    for r in old[:max(0, 2 - len(revisits))]:
=======
    for r in old[:2]:
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        tasks.append({
            "kind": "revise", "title": r["title"], "problem_text": r["problem_text"], "question_id": r["question_id"],
            "done": bool(r["done_today"]),
            "why": "Practised today ✓" if r["done_today"] else f"Last practised {_ago(on, r['prev_day'])}",
        })
    new_today = any(r["first_day"] == today for r in rows)
    if not rows:
        tasks.append({"kind": "new", "title": "Warm up with Two Sum", "demo": True, "done": False, "why": "2 minutes · 5 small steps"})
    nxt = None if new_today else bank.next_question(db, user_id)
    if nxt:   # the next question from our bank, in syllabus order
        tasks.append({"kind": "new", "title": nxt["title"], "question_id": nxt["id"], "done": False,
                      "why": f"{nxt['pattern']} · {nxt['difficulty']}"})
    else:
        tasks.append({
            "kind": "new", "title": "Solve 1 new problem", "done": new_today,
            "why": "Done ✓" if new_today else "Paste any problem you're stuck on",
        })
<<<<<<< HEAD
    # Revision engine: problems due for a quick recall quiz
    due = revision.due_count(db, user_id, on)
    if due:
        tasks.append({"kind": "recall", "title": f"Recall quiz: {due} problem{'s' if due > 1 else ''} due", "done": False,
                      "why": "Quick taps · +2 XP each right answer"})
    elif revision.answered_today(db, user_id):
        tasks.append({"kind": "recall", "title": "Recall quiz", "done": True, "why": "Done ✓ Your memory is fresh"})
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    done = sum(t["done"] for t in tasks)
    return {"tasks": tasks, "done": done, "total": len(tasks), "all_done": done == len(tasks)}


def _ago(on: date, day: str) -> str:
    n = (on - date.fromisoformat(day)).days
    return "yesterday" if n == 1 else f"{n} days ago"


def vote(db: sqlite3.Connection, user_id: int, module: str) -> dict:
    if module not in MODULES:
        raise ValueError("unknown module")
    db.execute(
<<<<<<< HEAD
        "INSERT INTO module_votes (user_id, module, created_at) VALUES (?, ?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET module = excluded.module",
        (user_id, module, now()),
=======
        "INSERT INTO module_votes (user_id, module, created_at) VALUES (?, ?, datetime('now'))"
        " ON CONFLICT(user_id) DO UPDATE SET module = excluded.module",
        (user_id, module),
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    )
    return vote_counts(db, user_id)


def vote_counts(db: sqlite3.Connection, user_id: int | None = None) -> dict:
    counts = {m: 0 for m in MODULES}
    for r in db.execute("SELECT module, COUNT(*) AS n FROM module_votes GROUP BY module"):
        counts[r["module"]] = r["n"]
    mine = None
    if user_id:
        row = db.execute("SELECT module FROM module_votes WHERE user_id = ?", (user_id,)).fetchone()
        mine = row["module"] if row else None
    return {"counts": counts, "mine": mine}
