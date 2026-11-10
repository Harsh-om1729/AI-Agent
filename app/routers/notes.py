"""/api/dsa/notes (read/save the student's notes) and /api/dsa/quiz (spaced recall quiz)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import get_db
from app.routers.deps import require_user
from app.services import notes, revision

router = APIRouter(prefix="/api/dsa", tags=["notes"])


class NoteIn(BaseModel):
    key: str = Field(min_length=3, max_length=100)
    body: str = Field(max_length=notes.MAX_NOTE)


class AnswerIn(BaseModel):
    qid: str = Field(min_length=3, max_length=120)
    choice: str = Field(max_length=200)


@router.get("/notes")
def get_notes(keys: str = Query("", max_length=600), user: dict = Depends(require_user)):
    """?keys=q:arr-freq-01,p:arr-freq -> {"notes": {key: body}} (missing keys = no note yet)."""
    wanted = [k for k in keys.split(",") if k][:10]
    with get_db() as db:
        return {"notes": notes.get_many(db, user["id"], wanted)}


@router.post("/notes")
def save_note(body: NoteIn, user: dict = Depends(require_user)):
    with get_db() as db:
        if not notes.valid_key(db, user["id"], body.key):
            raise HTTPException(status_code=404, detail="Can't save a note there.")
        return {"key": body.key, "body": notes.save(db, user["id"], body.key, body.body)}


@router.get("/quiz")
def quiz(user: dict = Depends(require_user)):
    with get_db() as db:
        return revision.make_quiz(db, user["id"])


@router.post("/quiz/answer")
def quiz_answer(body: AnswerIn, user: dict = Depends(require_user)):
    with get_db() as db:
        try:
            return revision.answer(db, user["id"], body.qid, body.choice)
        except ValueError as err:
            raise HTTPException(status_code=404, detail=str(err))
