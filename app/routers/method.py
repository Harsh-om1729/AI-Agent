"""/api/dsa/revisit, /api/dsa/mistakes, /api/dsa/notebook: the study method (revisit 1-3-7, notebook)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import get_db
from app.routers.deps import require_user
from app.services import method

router = APIRouter(prefix="/api/dsa", tags=["method"])


class RevisitIn(BaseModel):
    key: str = Field(min_length=3, max_length=100)
    title: str = Field(min_length=1, max_length=120)
    question_id: str | None = Field(default=None, max_length=100)
    problem_text: str | None = Field(default=None, max_length=4000)
    hard: bool


class MistakeIn(BaseModel):
    body: str = Field(min_length=3, max_length=300)
    key: str | None = Field(default=None, max_length=100)
    title: str | None = Field(default=None, max_length=120)
    question_id: str | None = Field(default=None, max_length=100)


@router.post("/revisit")
def revisit(body: RevisitIn, user: dict = Depends(require_user)):
    """😓 Hard -> back after 1, 3, 7 days (in Today's mission). 😀 Easy -> no revisit."""
    with get_db() as db:
        if not method.valid_item(db, body.key, body.question_id):
            raise HTTPException(status_code=404, detail="Can't plan a revisit for that problem.")
        return method.plan(db, user["id"], key=body.key, title=body.title.strip(), question_id=body.question_id,
                           problem_text=body.problem_text, hard=body.hard)


@router.post("/mistakes")
def add_mistake(body: MistakeIn, user: dict = Depends(require_user)):
    with get_db() as db:
        if body.key and not method.valid_item(db, body.key, body.question_id):
            raise HTTPException(status_code=404, detail="Unknown problem.")
        try:
            return method.add_mistake(db, user["id"], body.body, body.key, body.title, body.question_id)
        except ValueError as err:
            raise HTTPException(status_code=422, detail=str(err))


@router.get("/mistakes")
def list_mistakes(key: str = Query("", max_length=100), user: dict = Depends(require_user)):
    with get_db() as db:
        return {"mistakes": method.mistakes(db, user["id"], key or None)}


@router.delete("/mistakes/{mistake_id}")
def delete_mistake(mistake_id: int, user: dict = Depends(require_user)):
    with get_db() as db:
        if not method.delete_mistake(db, user["id"], mistake_id):
            raise HTTPException(status_code=404, detail="Mistake not found.")
    return {"ok": True}


@router.get("/notebook")
def notebook(user: dict = Depends(require_user)):
    with get_db() as db:
        return method.notebook(db, user["id"])
