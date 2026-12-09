"""/api/dsa/*: guided steps, saving attempts, progress."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agents.dsa_steps import demo_steps, make_steps
from app.db import get_db
<<<<<<< HEAD
from app.llm.client import LLMError, friendly
from app.routers.deps import require_user
from app.services import method, xp
=======
from app.llm.client import LLMError
from app.routers.deps import require_user
from app.services import xp
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

router = APIRouter(prefix="/api/dsa", tags=["dsa"])


class ProblemIn(BaseModel):
    problem: str


class StepResult(BaseModel):
    used_hint: bool = False
    wrong_tries: int = Field(default=0, ge=0, le=50)


class AttemptIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    difficulty: str | None = Field(default=None, max_length=20)
    problem_text: str | None = Field(default=None, max_length=4000)
    question_id: str | None = Field(default=None, max_length=100)
<<<<<<< HEAD
    problem_key: str | None = Field(default=None, max_length=100)   # pasted problems: for revisits
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    steps: list[StepResult] = Field(min_length=1, max_length=10)


@router.get("/demo")
def demo():
    """Two Sum, instantly, no login needed: the student starts within 10 seconds."""
    return demo_steps()


@router.post("/steps")
def steps(body: ProblemIn, user: dict = Depends(require_user)):
    """Paste any problem -> AI makes 5 guided steps. Login needed (protects the free AI quota)."""
    problem = body.problem.strip()
    if len(problem) < 10:
        raise HTTPException(status_code=400, detail="Please write the full problem (at least 10 characters).")
    try:
        return make_steps(problem[:4000])
    except LLMError as err:
<<<<<<< HEAD
        raise HTTPException(status_code=502, detail=friendly(err))
=======
        raise HTTPException(status_code=502, detail=str(err))
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


@router.post("/attempt")
def attempt(body: AttemptIn, user: dict = Depends(require_user)):
    """Save a finished problem. The server works out the XP from the step results."""
    with get_db() as db:
        qid = body.question_id
        if qid and not db.execute("SELECT 1 FROM questions WHERE id = ?", (qid,)).fetchone():
            qid = None   # unknown id: save it like a pasted problem
<<<<<<< HEAD
        out = xp.record_attempt(
=======
        return xp.record_attempt(
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
            db, user["id"],
            title=body.title.strip(),
            difficulty=body.difficulty,
            problem_text=body.problem_text,
            steps=[s.model_dump() for s in body.steps],
            question_id=qid,
        )
<<<<<<< HEAD
        # Solving it again on a revisit day moves its 1-3-7 plan forward.
        key = "q:" + qid if qid else ("w:" + body.problem_key if body.problem_key else None)
        out["revisit"] = method.mark_done(db, user["id"], key) if key else None
        return out
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


@router.get("/progress")
def progress(user: dict = Depends(require_user)):
    with get_db() as db:
        return xp.progress(db, user["id"])
