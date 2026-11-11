"""Agent `dsa_tutor` (dsa_tutor.txt): helps ONE student with ONE question, one hint level at a time.

Tools (bound to the logged-in student; the model never chooses the user):
  get_question(id)              statement, key points, solution (the solution is for the model's eyes only)
  search_knowledge(query)       our checked notes (RAG), never solution code or hidden tests
  get_student_history(pattern)  what this student solved in the pattern + key points they missed before
  get_failing_test(submission_id)  the ONE failing test of THEIR submission
Max 4 model turns. The checker below refuses replies that jump the hint ladder or leak code.
"""
import json
import re
import sqlite3

from app.llm import prompts
from app.llm.client import Tool
from app.services import bank, revise

NAME = "dsa_tutor"
MAX_STEPS = 4
TEMPERATURE = 0.5
MODES = ("doubt", "code_failed")
MAX_REPLY = 360
_CODE_LINE = re.compile(r"^\s*(def |for |while |if |elif |else:|return\b|print\(|import |class |\w+(\[.*\])?\s*[+\-*/]?=[^=]|\w+\.\w+\(.*\)\s*$)")


def prompt(q: dict, mode: str, hint_level: int, submission_id: int | None, message: str, code: str) -> str:
    return prompts.build(NAME, question_id=q["id"], pattern=q["pattern"], mode=mode, hint_level=hint_level,
                         submission_id=submission_id if submission_id else "none",
                         student_message=prompts.student(message) or "(no message)",
                         student_code=prompts.student(code) or "(no code)")


def make_tools(db: sqlite3.Connection, user_id: int, search_fn=None) -> list[Tool]:
    def get_question(id: str) -> dict:
        q = bank.load(db, str(id))
        if not q:
            return {"error": "no such question"}
        return {"id": q["id"], "title": q["title"], "pattern": q["pattern"], "statement": q["statement"],
                "input_format": q.get("input_format", ""), "key_points": q["key_points"],
                "solution_for_you_only": q["solution"]["code"], "time": q["solution"]["time"], "space": q["solution"]["space"]}

    def search_knowledge(query: str) -> dict:
        try:
            from app.rag.search import search
            hits = (search_fn or search)(db, str(query), k=4)
        except RuntimeError:
            return {"results": [], "note": "notes search is not ready"}
        out = []
        for h in hits:
            row = db.execute("SELECT title FROM questions WHERE id = ?", (h["question_id"],)).fetchone()
            out.append({"question_id": h["question_id"], "title": row["title"] if row else "", "text": h["text"]})
        return {"results": out}

    def get_student_history(pattern: str) -> dict:
        solved = []
        for r in bank.ordered_questions(db):
            if r["pattern"].lower() != str(pattern).lower():
                continue
            done = db.execute("SELECT 1 FROM attempts WHERE user_id = ? AND question_id = ? UNION "
                              "SELECT 1 FROM submissions WHERE user_id = ? AND question_id = ? AND passed = total",
                              (user_id, r["id"], user_id, r["id"])).fetchone()
            if done:
                solved.append({"id": r["id"], "title": r["title"]})
        missed = [{"question": m["title"], "point": m["point"]} for m in revise.missed_points(db, user_id, pattern=str(pattern))[:8]]
        return {"solved_in_pattern": solved, "missed_before": missed}

    def get_failing_test(submission_id: int) -> dict:
        row = db.execute("SELECT question_id, fail_json FROM submissions WHERE id = ? AND user_id = ?",
                         (int(submission_id), user_id)).fetchone()
        if not row or not row["fail_json"]:
            return {"error": "no failing test saved for that submission"}
        return {"question_id": row["question_id"], **json.loads(row["fail_json"])}

    one = lambda name, typ: {"type": "object", "properties": {name: {"type": typ}}, "required": [name]}   # noqa: E731
    return [
        Tool("get_question", "The question: statement, key points and the solution (never show the solution).",
             one("id", "string"), get_question),
        Tool("search_knowledge", "Our checked notes and similar questions.", one("query", "string"), search_knowledge),
        Tool("get_student_history", "What this student solved in a pattern and key points they missed before.",
             one("pattern", "string"), get_student_history),
        Tool("get_failing_test", "The one failing test of the student's submission: input, expected, their output.",
             one("submission_id", "integer"), get_failing_test),
    ]


def _secret_lines(solution_code: str, student_code: str) -> list[str]:
    own = {ln.strip() for ln in student_code.splitlines()}
    return [ln.strip() for ln in solution_code.splitlines() if len(ln.strip()) >= 18 and ln.strip() not in own]


def make_validator(db: sqlite3.Connection, hint_level: int, solution_code: str, student_code: str):
    secret = _secret_lines(solution_code, student_code)

    def validate(data: dict) -> None:
        reply = data.get("reply")
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("'reply' must be a non-empty string")
        if len(reply) > MAX_REPLY:
            raise ValueError(f"'reply' is {len(reply)} characters; max 3 short lines (under {MAX_REPLY})")
        if "```" in reply:
            raise ValueError("no code blocks in 'reply'; explain in words")
        if sum(1 for ln in reply.splitlines() if _CODE_LINE.match(ln)) > 2:
            raise ValueError("'reply' shows more than 2 lines of code; give the idea in words")
        for ln in secret:
            if ln in reply:
                raise ValueError("'reply' copies a line of the solution; never give the solution")
        level = data.get("hint_level")
        if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 3:
            raise ValueError("'hint_level' must be 1, 2 or 3")
        if level > hint_level + 1:
            raise ValueError(f"the hint level so far is {hint_level}; give level {min(3, hint_level + 1)} only, never jump ahead")
        rel = data.get("related_question_id")
        if rel is not None and (not isinstance(rel, str) or not db.execute("SELECT 1 FROM questions WHERE id = ?", (rel,)).fetchone()):
            raise ValueError("'related_question_id' must be a question id from the tools, or null")
        mp = data.get("missed_point")
        if mp is not None and not isinstance(mp, str):
            raise ValueError("'missed_point' must be text or null")
    return validate
