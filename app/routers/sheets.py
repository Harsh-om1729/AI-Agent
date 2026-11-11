"""/api/dsa/sheets/{name}, /api/dsa/sheets/mine (add/remove links), /api/dsa/progress: the Sheet Tracker."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db
from app.routers.deps import optional_user, require_user
from app.services import sheets

router = APIRouter(prefix="/api/dsa", tags=["sheets"])


class LinksIn(BaseModel):
    links: str = Field(min_length=1, max_length=20_000)
    topic: str = Field(min_length=1, max_length=40)
    difficulty: str = ""


class ProgressIn(BaseModel):
    key: str = Field(min_length=3, max_length=80)
    status: str | None = None
    note: str | None = Field(default=None, max_length=sheets.MAX_NOTE)


@router.get("/sheets/{name}")
def get_sheet(name: str, user: dict | None = Depends(optional_user)):
    """'ours' and 'striver' can be browsed without login (statuses need login). 'mine' needs login."""
    with get_db() as db:
        if name == "ours":
            return sheets.our_sheet(db, user["id"] if user else None)
        if name == "striver":
            return sheets.striver_sheet(db, user["id"] if user else None)
        if name == "mine":
            if not user:
                raise HTTPException(status_code=401, detail="Please log in first.")
            return sheets.my_sheet(db, user["id"])
    raise HTTPException(status_code=404, detail="No such sheet. Pick 'ours', 'striver' or 'mine'.")


@router.post("/sheets/mine")
def add_links(body: LinksIn, user: dict = Depends(require_user)):
    if body.difficulty not in sheets.DIFFICULTIES:
        raise HTTPException(status_code=400, detail="Difficulty must be Easy, Medium or Hard.")
    with get_db() as db:
        result = sheets.add_links(db, user["id"], body.links, body.topic.strip(), body.difficulty)
    if not result["added"] and not result["already_there"]:
        raise HTTPException(status_code=400, detail="No problem links found. Paste links from LeetCode, GeeksforGeeks, Striver (takeuforward), Codeforces, CodeChef, HackerRank, InterviewBit or Code360.")
    return result


@router.delete("/sheets/mine/{item_id}")
def remove(item_id: int, user: dict = Depends(require_user)):
    with get_db() as db:
        if not sheets.remove_item(db, user["id"], item_id):
            raise HTTPException(status_code=404, detail="Not in your sheet.")
    return {"ok": True}


@router.post("/progress")
def progress(body: ProgressIn, user: dict = Depends(require_user)):
    """Tick a problem (To do / Done / Revise) and/or save a short note."""
    if body.status is None and body.note is None:
        raise HTTPException(status_code=400, detail="Send a status or a note.")
    if body.status is not None and body.status not in sheets.STATUSES:
        raise HTTPException(status_code=400, detail="Status must be todo, done or revise.")
    with get_db() as db:
        if not sheets.valid_key(db, user["id"], body.key):
            raise HTTPException(status_code=404, detail="That problem isn't in your sheets.")
        return sheets.set_progress(db, user["id"], body.key, body.status, body.note)
