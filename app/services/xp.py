"""XP, levels and streaks: the small wins that bring students back.

Rules (PLACEMENT_GUIDE.md section 4):
- A guided step answered without a hint = 10 XP, with a hint = 5 XP.
- Streak = days in a row with at least one finished problem (India time).
"""
import json
import sqlite3
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.db import now

XP_STEP = 10
XP_STEP_WITH_HINT = 5
STUDENT_TZ = ZoneInfo("Asia/Kolkata")

# XP needed to reach each level: level 1 starts at 0, level 2 at 50, ...
# Early levels come fast (small wins), later ones take longer.
LEVELS = [0, 50, 120, 220, 350, 520, 750, 1050, 1400, 1800, 2300]
LEVEL_STEP_AFTER = 600  # after the table, every level needs +600 XP


def today() -> date:
    return datetime.now(STUDENT_TZ).date()


def level_start(level: int) -> int:
    """XP at which `level` (1-based) begins."""
    if level <= len(LEVELS):
        return LEVELS[level - 1]
    return LEVELS[-1] + (level - len(LEVELS)) * LEVEL_STEP_AFTER


def level_for(xp: int) -> int:
    level = 1
    while xp >= level_start(level + 1):
        level += 1
    return level


def step_xp(used_hint: bool) -> int:
    return XP_STEP_WITH_HINT if used_hint else XP_STEP


def total_xp(db: sqlite3.Connection, user_id: int) -> int:
    row = db.execute("SELECT COALESCE(SUM(amount), 0) AS t FROM xp_events WHERE user_id = ?", (user_id,)).fetchone()
    return row["t"]


def streak_info(db: sqlite3.Connection, user_id: int, on: date | None = None) -> dict:
    """Current streak as the student should see it (0 if they missed a day)."""
    on = on or today()
    row = db.execute("SELECT current, best, last_day FROM streaks WHERE user_id = ?", (user_id,)).fetchone()
    if not row or not row["last_day"]:
        return {"current": 0, "best": 0, "practiced_today": False}
    last = date.fromisoformat(row["last_day"])
    alive = last >= on - timedelta(days=1)
    return {"current": row["current"] if alive else 0, "best": row["best"], "practiced_today": last == on}


def bump_streak(db: sqlite3.Connection, user_id: int, on: date | None = None) -> bool:
    """Count today's practice. Returns True if the streak grew today."""
    on = on or today()
    row = db.execute("SELECT current, best, last_day FROM streaks WHERE user_id = ?", (user_id,)).fetchone()
    if row and row["last_day"] == on.isoformat():
        return False  # already counted today
    if row and row["last_day"] == (on - timedelta(days=1)).isoformat():
        current = row["current"] + 1
    else:
        current = 1
    best = max(current, row["best"] if row else 0)
    db.execute(
        "INSERT INTO streaks (user_id, current, best, last_day) VALUES (?, ?, ?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET current = excluded.current, best = excluded.best, last_day = excluded.last_day",
        (user_id, current, best, on.isoformat()),
    )
    return True


def progress(db: sqlite3.Connection, user_id: int) -> dict:
    """Everything the top bar and home screen need."""
    xp = total_xp(db, user_id)
    lvl = level_for(xp)
    recent = db.execute(
        "SELECT id, title, difficulty, xp, hints_used, created_at FROM attempts"
        " WHERE user_id = ? ORDER BY id DESC LIMIT 5",
        (user_id,),
    ).fetchall()
    solved = db.execute("SELECT COUNT(*) AS n FROM attempts WHERE user_id = ?", (user_id,)).fetchone()["n"]
    return {
        "xp": xp,
        "level": lvl,
        "level_start": level_start(lvl),
        "next_level_at": level_start(lvl + 1),
        "streak": streak_info(db, user_id),
        "solved": solved,
        "recent": [dict(r) for r in recent],
    }


def record_attempt(
    db: sqlite3.Connection,
    user_id: int,
    *,
    title: str,
    difficulty: str | None,
    problem_text: str | None,
    steps: list[dict],
    question_id: str | None = None,
) -> dict:
    """Save a finished problem, give XP, update the streak. XP is worked out here, not by the browser."""
    earned = sum(step_xp(bool(s.get("used_hint"))) for s in steps)
    hints = sum(1 for s in steps if s.get("used_hint"))
    wrong = sum(int(s.get("wrong_tries") or 0) for s in steps)
    level_before = level_for(total_xp(db, user_id))

    cur = db.execute(
        "INSERT INTO attempts (user_id, question_id, title, difficulty, problem_text, steps_json,"
        " steps_total, hints_used, wrong_tries, xp, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, question_id, title, difficulty, problem_text, json.dumps(steps), len(steps), hints, wrong, earned, now()),
    )
    attempt_id = cur.lastrowid
    db.execute(
        "INSERT INTO xp_events (user_id, amount, reason, attempt_id, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, earned, "guided_problem", attempt_id, now()),
    )
    streak_grew = bump_streak(db, user_id)
    after = progress(db, user_id)
    return {
        "attempt_id": attempt_id,
        "xp_earned": earned,
        "leveled_up": after["level"] > level_before,
        "streak_grew": streak_grew,
        "progress": after,
    }
