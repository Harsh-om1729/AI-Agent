<<<<<<< HEAD
"""/api/dsa/map, /question/{id}, /run/{id}, /submit/{id}, /ask/{id}, /feedback/{id}, /revise/{id}, /tutor/{id}.

Question bank, doubt helper, teacher feedback, Revise mode (pseudo_check) and the tutor agent (dsa_tutor)."""
=======
"""/api/dsa/map, /api/dsa/question/{id}, /api/dsa/run/{id}, /api/dsa/submit/{id}: our question bank."""
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db, now
<<<<<<< HEAD
from app.llm.client import LLMError, NoProviderError, call_llm, friendly, run_agent
from app.llm.prompts import doubt_answer, dsa_tutor, teacher_feedback, with_rules
from app.rag.search import search, sources as rag_sources
from app.routers.code import check_daily_runs
from app.routers.deps import optional_user, require_user
from app.services import bank, code_runner, judge, method, revise, revision, sheets, xp
=======
from app.routers.code import check_daily_runs
from app.routers.deps import optional_user, require_user
from app.services import bank, code_runner, judge
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

router = APIRouter(prefix="/api/dsa", tags=["questions"])


class CodeIn(BaseModel):
    language: str = "python"
    code: str = Field(min_length=1, max_length=20_000)


<<<<<<< HEAD
class DoubtIn(BaseModel):
    doubt: str = Field(min_length=5, max_length=300)


class FailedTest(BaseModel):
    input: str = Field(default="", max_length=600)
    expected: str = Field(default="", max_length=300)
    got: str = Field(default="", max_length=300)


class ReviseIn(BaseModel):
    text: str = Field(default="", max_length=1500)
    hints_used: int = Field(default=0, ge=0, le=50)
    time_sec: int = Field(default=0, ge=0, le=24 * 3600)


class TutorIn(BaseModel):
    mode: str = Field(pattern="^(doubt|code_failed)$")
    message: str = Field(default="", max_length=300)
    code: str = Field(default="", max_length=20_000)
    submission_id: int | None = None


class FeedbackIn(BaseModel):
    language: str = Field(default="python", max_length=20)
    code: str = Field(min_length=1, max_length=20_000)
    failed: FailedTest | None = None      # the failing test the student is looking at (optional)


XP_FIRST_FEEDBACK = 3       # first teacher feedback on each question
DOUBTS_PER_DAY = 20
XP_FIRST_DOUBT = 2          # first doubt asked on each question
NO_NOTES = "I don't have notes on this yet. Try the 💡 Hint, or ask about this question's idea."


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD
        view = bank.student_view(db, q, user["id"] if user else None)
    view["pattern_id"] = (sheets.our_item(question_id) or {}).get("pattern_id")   # for pattern notes
    return view
=======
        return bank.student_view(db, q, user["id"] if user else None)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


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
<<<<<<< HEAD
        raise HTTPException(status_code=502, detail=friendly(err))
    with get_db() as db:
        db.execute("INSERT INTO code_runs (user_id, language, ok, created_at) VALUES (?, 'python', ?, ?)",
                   (user["id"], int(result["status"] == "Accepted"), now()))
        reward = bank.record(db, user["id"], q, kind, result, tests)
        if kind == "submit" and result["status"] == "Accepted":    # counts as a revisit when one is due
            reward["revisit"] = method.mark_done(db, user["id"], "q:" + q["id"])
=======
        raise HTTPException(status_code=502, detail=str(err))
    with get_db() as db:
        db.execute("INSERT INTO code_runs (user_id, language, ok, created_at) VALUES (?, 'python', ?, ?)",
                   (user["id"], int(result["status"] == "Accepted"), now()))
        reward = bank.record(db, user["id"], q, kind, result)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD


def _doubts_left(user_id: int) -> int:
    """Raise 429 when today's doubts (India day) are used up; else how many are left before this one."""
    with get_db() as db:
        used = db.execute("SELECT COUNT(*) AS n FROM doubt_log WHERE user_id = ? AND created_at >= ?",
                          (user_id, revision.ist_day_start_utc())).fetchone()["n"]
    if used >= DOUBTS_PER_DAY:
        raise HTTPException(status_code=429, detail=f"You used all {DOUBTS_PER_DAY} AI questions for today. Come back tomorrow!")
    return DOUBTS_PER_DAY - used


@router.post("/ask/{question_id}")
def ask_doubt(question_id: str, body: DoubtIn, user: dict = Depends(require_user)):
    """Student's doubt -> find our closest notes -> short AI answer made ONLY from them.

    Only the question title, the doubt and our notes go to the AI. Never the student's name or email.
    """
    q = _question(question_id)
    doubt = " ".join(body.doubt.split())
    if len(doubt) < 5:
        raise HTTPException(status_code=422, detail="Please write your doubt (at least 5 characters).")
    left = _doubts_left(user["id"])
    try:
        with get_db() as db:
            hits = search(db, f"{q['title']} {doubt}")
    except RuntimeError as err:          # embedding model not installed
        raise HTTPException(status_code=503, detail=f"The doubt helper isn't ready yet: {err}")
    if not hits:                         # index not built yet: don't bother the AI
        answer = {"answer": NO_NOTES, "found": False}
    else:
        try:
            answer, _ = call_llm(doubt_answer.NAME, with_rules(doubt_answer.SYSTEM_PROMPT),
                                 doubt_answer.user_message(q["title"], doubt, hits), doubt_answer.validate)
        except NoProviderError:
            return {"answer": "The doubt helper needs an AI key, and none is set up yet. Try the 💡 Hint or the 🔑 key points meanwhile.",
                    "found": False, "sources": [], "xp_earned": 0, "doubts_left": left}
        except LLMError as err:
            raise HTTPException(status_code=502, detail=friendly(err))
    found = bool(answer["found"])
    sources = []
    if found:
        with get_db() as db:
            for src in rag_sources(db, hits):                               # unique, best first
                sources.append({"question_id": src["id"], "title": src["title"]})
    out = {"answer": answer["answer"].replace("\\n", "\n").strip(), "found": found, "sources": sources, "xp_earned": 0, "doubts_left": left - 1}
    _log_and_reward(user["id"], q["id"], found, "doubt:" + q["id"], XP_FIRST_DOUBT, out)
    return out


def _log_and_reward(user_id: int, question_id: str, found: bool, reason: str, amount: int, out: dict) -> None:
    """Count this AI question for the daily limit; give XP the first time (per question) and add it to `out`."""
    with get_db() as db:
        db.execute("INSERT INTO doubt_log (user_id, question_id, found, created_at) VALUES (?, ?, ?, ?)",
                   (user_id, question_id, int(found), now()))
        if not db.execute("SELECT 1 FROM xp_events WHERE user_id = ? AND reason = ?", (user_id, reason)).fetchone():
            before = xp.level_for(xp.total_xp(db, user_id))
            db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
                       (user_id, amount, reason, now()))
            out["xp_earned"] = amount
            out["leveled_up"] = xp.level_for(xp.total_xp(db, user_id)) > before
            out["progress"] = xp.progress(db, user_id)


@router.post("/feedback/{question_id}")
def feedback(question_id: str, body: FeedbackIn, user: dict = Depends(require_user)):
    """Teacher feedback on the student's OWN code: what is right, where it misses, what to try next.

    The AI gets the question, our notes, our solution (to compare, never to show) and the student's code.
    Never the student's name or email. A checker blocks replies that leak the solution.
    """
    q = _question(question_id)
    code = body.code.strip()
    if len(code) < 20:
        raise HTTPException(status_code=422, detail="Write a few lines of code first, then ask the teacher.")
    left = _doubts_left(user["id"])
    with get_db() as db:      # the result comes from OUR records, so the browser can't fake a pass
        last = db.execute("SELECT kind, passed, total FROM submissions WHERE user_id = ? AND question_id = ?"
                          " ORDER BY id DESC LIMIT 1", (user["id"], q["id"])).fetchone()
    result = None
    if last:
        result = {"kind": "hidden" if last["kind"] == "submit" else "example", "passed": last["passed"], "total": last["total"]}
        if body.failed and last["passed"] < last["total"]:
            result["failed"] = body.failed.model_dump()
    try:
        data, _ = call_llm(teacher_feedback.NAME, with_rules(teacher_feedback.SYSTEM_PROMPT),
                           teacher_feedback.user_message(q, body.language, code, result),
                           teacher_feedback.make_validator(q["solution"]["code"], code))
    except NoProviderError:
        raise HTTPException(status_code=503, detail="The teacher needs an AI key, and none is set up yet. Try the 💡 Hint meanwhile.")
    except LLMError as err:
        raise HTTPException(status_code=502, detail=friendly(err))
    out = {k: data[k].strip() for k in ("verdict", "good", "missed", "next", "ask")}
    out.update({"tested": bool(last), "xp_earned": 0, "doubts_left": left - 1})
    _log_and_reward(user["id"], q["id"], True, "feedback:" + q["id"], XP_FIRST_FEEDBACK, out)
    return out


@router.post("/revise/{question_id}")
def revise_mode(question_id: str, body: ReviseIn, user: dict = Depends(require_user)):
    """Revise mode: the student's approach from memory -> which key points they remembered."""
    q = _question(question_id)
    try:
        with get_db() as db:
            return revise.grade(db, user["id"], q, body.text, body.hints_used, body.time_sec)
    except NoProviderError:
        raise HTTPException(status_code=503, detail="Revise mode needs an AI key, and none is set up yet. Do the steps meanwhile.")
    except LLMError as err:
        raise HTTPException(status_code=502, detail=friendly(err))


XP_FIRST_TUTOR = 2


@router.post("/tutor/{question_id}")
def tutor(question_id: str, body: TutorIn, user: dict = Depends(require_user)):
    """The tutor agent: the NEXT hint level only (1 point at the problem, 2 name the idea, 3 the step in words)."""
    q = _question(question_id)
    message = " ".join(body.message.split())
    if body.mode == "doubt" and len(message) < 3:
        raise HTTPException(status_code=422, detail="Type your doubt in a few words first.")
    if body.mode == "code_failed" and not body.submission_id:
        raise HTTPException(status_code=422, detail="Run your code first, then ask for a hint.")
    left = _doubts_left(user["id"])
    with get_db() as db:
        level = revise.hint_level(db, user["id"], q["id"])
        try:
            res = run_agent(dsa_tutor.NAME, dsa_tutor.prompt(q, body.mode, level, body.submission_id, message, body.code),
                            "Help the student. Use the tools first.", dsa_tutor.make_tools(db, user["id"]),
                            dsa_tutor.make_validator(db, level, q["solution"]["code"], body.code),
                            max_steps=dsa_tutor.MAX_STEPS, temperature=dsa_tutor.TEMPERATURE)
        except NoProviderError:
            raise HTTPException(status_code=503, detail="The tutor needs an AI key, and none is set up yet. Try the 💡 Hint meanwhile.")
        except LLMError as err:
            raise HTTPException(status_code=502, detail=friendly(err))
        d = res.data
        revise.set_hint_level(db, user["id"], q["id"], d["hint_level"])
        related = None
        if d.get("related_question_id"):
            row = db.execute("SELECT id, title FROM questions WHERE id = ?", (d["related_question_id"],)).fetchone()
            related = {"id": row["id"], "title": row["title"]} if row else None
    out = {"reply": d["reply"].strip(), "hint_level": d["hint_level"], "related": related, "missed_point": d.get("missed_point"),
           "xp_earned": 0, "doubts_left": left - 1}
    _log_and_reward(user["id"], q["id"], True, "tutor:" + q["id"], XP_FIRST_TUTOR, out)
    return out
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
