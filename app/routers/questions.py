"""/api/dsa/map, /api/dsa/question/{id}, /api/dsa/run/{id}, /api/dsa/submit/{id}: our question bank."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db, now
from app.routers.code import check_daily_runs
from app.routers.deps import optional_user, require_user
from app.services import bank, code_runner, judge, sheets

router = APIRouter(prefix="/api/dsa", tags=["questions"])


class CodeIn(BaseModel):
    language: str = "python"
    code: str = Field(min_length=1, max_length=20_000)


def _question(question_id: str) -> dict:
    with get_db() as db:
        q = bank.load(db, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")
    return q


@router.get("/map")
def dsa_map(user: dict | None = Depends(optional_user)):
    """Anyone can browse (start within 10 seconds); progress ticks need login."""
    with get_db() as db:
        return bank.dsa_map(db, user["id"] if user else None)


@router.get("/question/{question_id}")
def question(question_id: str, user: dict | None = Depends(optional_user)):
    q = _question(question_id)
    with get_db() as db:
        view = bank.student_view(db, q, user["id"] if user else None)
    view["pattern_id"] = (sheets.our_item(question_id) or {}).get("pattern_id")   # for pattern notes
    return view


def _judge(question_id: str, body: CodeIn, user: dict, kind: str) -> dict:
    if body.language != "python":
        raise HTTPException(status_code=400, detail="Test runs are Python-only for now. For C++/Java/JS use ▶ Run with your own input.")
    q = _question(question_id)
    runs_left = check_daily_runs(user["id"])
    tests = bank.sample_tests(q) if kind == "run" else q["tests"]
    try:
        result = judge.grade(body.code, tests, time_limit=3 if kind == "run" else 6)
    except code_runner.NotConfigured as err:
        raise HTTPException(status_code=503, detail=str(err))
    except code_runner.RunnerError as err:
        raise HTTPException(status_code=502, detail=str(err))
    with get_db() as db:
        db.execute("INSERT INTO code_runs (user_id, language, ok, created_at) VALUES (?, 'python', ?, ?)",
                   (user["id"], int(result["status"] == "Accepted"), now()))
        reward = bank.record(db, user["id"], q, kind, result)
    # What the student sees per test. Sample tests: everything. Hidden tests: only the FIRST failing one
    # in full (input, expected, yours), so they can debug without seeing the whole test set.
    rows, first_fail_shown = [], False
    for n, (t, r) in enumerate(zip(tests, result["rows"]), 1):
        row = {"n": n, "pass": r["pass"], "error": r["error"]}
        if kind == "run" or (not r["pass"] and not first_fail_shown):
            row.update({"input": t["input"], "expected": t["output"], "got": r["got"]})
            first_fail_shown = first_fail_shown or not r["pass"]
        rows.append(row)
    out = {"kind": kind, "status": result["status"], "passed": result["passed"], "total": result["total"],
           "rows": rows, "stderr": result["stderr"], "time": result["time"], "runs_left": runs_left - 1, **reward}
    if result["status"] != "Accepted":
        out["hint"] = bank.failure_hint(q)
    return out


@router.post("/run/{question_id}")
def run_samples(question_id: str, body: CodeIn, user: dict = Depends(require_user)):
    """Run on the 2 example tests (shows everything)."""
    return _judge(question_id, body, user, "run")


@router.post("/submit/{question_id}")
def submit(question_id: str, body: CodeIn, user: dict = Depends(require_user)):
    """Run on the hidden tests. First Accepted = +20 XP."""
    return _judge(question_id, body, user, "submit")
