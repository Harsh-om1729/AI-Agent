"""Our question bank: the DSA map, one question for a student, progress, and Submit rewards."""
import json
import sqlite3

from app.db import now
from app.services import xp

XP_ACCEPTED = 20   # first time all hidden tests pass for a question


def _statuses(db: sqlite3.Connection, user_id: int | None) -> dict[str, str]:
    """question id -> 'accepted' (Submit passed) | 'solved' (guided steps done) | 'tried'."""
    if not user_id:
        return {}
    status: dict[str, str] = {}
    for r in db.execute("SELECT DISTINCT question_id FROM submissions WHERE user_id = ?", (user_id,)):
        status[r["question_id"]] = "tried"
    for r in db.execute("SELECT DISTINCT question_id FROM attempts WHERE user_id = ? AND question_id IS NOT NULL", (user_id,)):
        status[r["question_id"]] = "solved"
    for r in db.execute("SELECT DISTINCT question_id FROM submissions WHERE user_id = ? AND kind = 'submit' AND passed = total", (user_id,)):
        status[r["question_id"]] = "accepted"
    return status


def ordered_questions(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT q.id, q.title, q.difficulty, f.id AS family_id, f.name AS family, p.id AS pattern_id, p.name AS pattern,"
        " t.id AS topic_id, t.name AS topic"
        " FROM questions q JOIN families f ON f.id = q.family_id JOIN patterns p ON p.id = f.pattern_id"
        " JOIN topics t ON t.id = p.topic_id WHERE q.checked = 1"
        " ORDER BY t.order_no, p.order_no, f.order_no, q.order_in_family"
    ).fetchall()


def dsa_map(db: sqlite3.Connection, user_id: int | None) -> dict:
    """Topics -> patterns -> families -> questions, with the student's status on each."""
    status = _statuses(db, user_id)
    topics: dict = {}
    for r in ordered_questions(db):
        t = topics.setdefault(r["topic_id"], {"id": r["topic_id"], "name": r["topic"], "patterns": {}})
        p = t["patterns"].setdefault(r["pattern_id"], {"id": r["pattern_id"], "name": r["pattern"], "families": {}})
        f = p["families"].setdefault(r["family_id"], {"id": r["family_id"], "name": r["family"], "questions": []})
        f["questions"].append({"id": r["id"], "title": r["title"], "difficulty": r["difficulty"], "status": status.get(r["id"], "new")})
    out = []
    for t in topics.values():
        pats = []
        for p in t["patterns"].values():
            fams = list(p["families"].values())
            qs = [q for f in fams for q in f["questions"]]
            pats.append({"id": p["id"], "name": p["name"], "families": fams,
                         "done": sum(q["status"] in ("solved", "accepted") for q in qs), "total": len(qs)})
        out.append({"id": t["id"], "name": t["name"], "patterns": pats,
                    "done": sum(p["done"] for p in pats), "total": sum(p["total"] for p in pats)})
    nxt = next_question(db, user_id)
    return {"topics": out, "next": nxt}


def next_question(db: sqlite3.Connection, user_id: int | None, after: str | None = None) -> dict | None:
    """First question (in syllabus order) the student hasn't solved yet; or the one after `after`."""
    status = _statuses(db, user_id)
    rows = ordered_questions(db)
    if after:
        ids = [r["id"] for r in rows]
        if after in ids:
            rows = rows[ids.index(after) + 1:]
    for r in rows:
        if status.get(r["id"]) not in ("solved", "accepted"):
            return {"id": r["id"], "title": r["title"], "difficulty": r["difficulty"], "pattern": r["pattern"]}
    return None


def load(db: sqlite3.Connection, question_id: str) -> dict | None:
    row = db.execute("SELECT data_json FROM questions WHERE id = ? AND checked = 1", (question_id,)).fetchone()
    return json.loads(row["data_json"]) if row else None


def student_view(db: sqlite3.Connection, q: dict, user_id: int | None) -> dict:
    """What the page needs. Never sends hidden tests or the brute-force code."""
    ex = q["examples"]
    nxt = next_question(db, user_id, after=q["id"])
    return {
        "question_id": q["id"], "title": q["title"], "difficulty": q["difficulty"],
        "topic": q["topic"], "pattern": q["pattern"], "family": q["family"],
        "statement": q["statement"], "input_format": q["input_format"], "output_format": q["output_format"],
        "constraints": q.get("constraints", ""),
        "example": f"{ex[0]['input']}  →  {ex[0]['output']}".replace("\n", " ⏎ "),
        "example_why": ex[0]["why"], "examples": ex,
        "sample_input": ex[0]["input"], "sample_output": ex[0]["output"],
<<<<<<< HEAD
        "steps": q["steps"], "teaser": q.get("teaser"), "brute": q.get("brute"), "trace": q.get("trace"), "blanks": q.get("blanks"), "solution": q["solution"],
=======
        "steps": q["steps"], "trace": q.get("trace"), "blanks": q.get("blanks"), "solution": q["solution"],
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        "key_points": q["key_points"], "practice_links": q.get("practice_links", []),
        "hidden_tests": len(q["tests"]), "status": _statuses(db, user_id).get(q["id"], "new"),
        "next": nxt, "updated_at": q.get("updated_at"),
    }


def sample_tests(q: dict) -> list[dict]:
    return [{"input": e["input"], "output": e["output"]} for e in q["examples"]]


def failure_hint(q: dict) -> str:
    """A nudge, never the answer: the 'key insight' step's hint."""
    for s in q["steps"]:
        if s.get("label", "").lower().startswith("find the key"):
            return s["hint"]
    return q["steps"][-1]["hint"]


<<<<<<< HEAD
def record(db: sqlite3.Connection, user_id: int, q: dict, kind: str, result: dict, tests: list[dict] | None = None) -> dict:
    """Save a Run/Submit (+ its first failing test, for the tutor). First Accepted Submit gives XP and counts for the streak."""
=======
def record(db: sqlite3.Connection, user_id: int, q: dict, kind: str, result: dict) -> dict:
    """Save a Run/Submit. First Accepted Submit gives XP and counts for the streak."""
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    first_accept = False
    if kind == "submit" and result["status"] == "Accepted":
        first_accept = not db.execute(
            "SELECT 1 FROM submissions WHERE user_id = ? AND question_id = ? AND kind = 'submit' AND passed = total",
            (user_id, q["id"])).fetchone()
<<<<<<< HEAD
    fail = None
    for t, r in zip(tests or [], result.get("rows", [])):
        if not r["pass"]:
            fail = json.dumps({"input": t["input"][:600], "expected": t["output"][:300], "got": (r.get("got") or "")[:300],
                               "error": (r.get("error") or "")[:300]})
            break
    cur = db.execute("INSERT INTO submissions (user_id, question_id, kind, passed, total, fail_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (user_id, q["id"], kind, result["passed"], result["total"], fail, now()))
    reward = {"xp_earned": 0, "leveled_up": False, "streak_grew": False, "submission_id": cur.lastrowid}
=======
    db.execute("INSERT INTO submissions (user_id, question_id, kind, passed, total, created_at) VALUES (?, ?, ?, ?, ?, ?)",
               (user_id, q["id"], kind, result["passed"], result["total"], now()))
    reward = {"xp_earned": 0, "leveled_up": False, "streak_grew": False}
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    if first_accept:
        before = xp.level_for(xp.total_xp(db, user_id))
        db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
                   (user_id, XP_ACCEPTED, "accepted:" + q["id"], now()))
        reward["streak_grew"] = xp.bump_streak(db, user_id)
        reward["xp_earned"] = XP_ACCEPTED
        reward["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
    reward["progress"] = xp.progress(db, user_id)
    return reward
