"""Home screen API: progress report, today's mission, time tracking, module vote."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db
from app.routers.deps import require_user
from app.services import home

router = APIRouter(tags=["home"])


class PingIn(BaseModel):
    seconds: int = Field(ge=1, le=600)


class VoteIn(BaseModel):
    module: str


@router.get("/api/home/progress")
def progress(user: dict = Depends(require_user)):
    with get_db() as db:
        return home.progress_report(db, user["id"])


@router.get("/api/dsa/today")
def today(user: dict = Depends(require_user)):
    with get_db() as db:
        return home.today_mission(db, user["id"])


@router.post("/api/time/ping")
def ping(body: PingIn, user: dict = Depends(require_user)):
    """The page calls this every 30 s while the student is active on a problem."""
    with get_db() as db:
        total = home.log_time(db, user["id"], body.seconds)
    return {"today_minutes": round(total / 60)}


@router.get("/api/home/vote")
def votes(user: dict = Depends(require_user)):
    with get_db() as db:
        return home.vote_counts(db, user["id"])


@router.post("/api/home/vote")
def cast_vote(body: VoteIn, user: dict = Depends(require_user)):
    with get_db() as db:
        try:
            return home.vote(db, user["id"], body.module)
        except ValueError:
            raise HTTPException(status_code=400, detail="Pick one of the modules.")
<<<<<<< HEAD


@router.get("/api/home/tip")
def tip(user: dict = Depends(require_user)):
    """A tip made by mistake_tip when the student missed the same key point 3+ times (or null)."""
    from app.services import revise
    with get_db() as db:
        return {"tip": revise.current_tip(db, user["id"])}


@router.post("/api/home/tip/{tip_id}/dismiss")
def dismiss_tip(tip_id: int, user: dict = Depends(require_user)):
    from app.services import revise
    with get_db() as db:
        if not revise.dismiss_tip(db, user["id"], tip_id):
            raise HTTPException(status_code=404, detail="Tip not found.")
    return {"ok": True}
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
