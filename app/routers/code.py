"""/api/code/*: run code in the Judge0 sandbox, and save/load the student's work per problem."""
import json
import os
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db, now
from app.routers.deps import require_user
from app.services import code_runner

router = APIRouter(prefix="/api/code", tags=["code"])

KEY_RE = re.compile(r"^[a-z0-9-]{1,100}$")
MAX_DRAWING_BYTES = 500_000


def runs_per_day() -> int:
    """Each student gets this many runs a day, so one person can't use up the free quota."""
    return int(os.getenv("CODE_RUNS_PER_DAY", "40"))


def check_daily_runs(user_id: int) -> int:
    """Raise 429 when today's runs are used up; else return how many are left (before this one)."""
    today = datetime.now(timezone.utc).date().isoformat()
    with get_db() as db:
        used = db.execute(
            "SELECT COUNT(*) AS n FROM code_runs WHERE user_id = ? AND created_at >= ?", (user_id, today)
        ).fetchone()["n"]
    if used >= runs_per_day():
        raise HTTPException(status_code=429, detail=f"You used all {runs_per_day()} runs for today. Come back tomorrow!")
    return runs_per_day() - used


class RunIn(BaseModel):
    language: str
    code: str = Field(min_length=1, max_length=20_000)
    stdin: str = Field(default="", max_length=5_000)


class WorkIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    language: str | None = None
    code: str | None = Field(default=None, max_length=20_000)
    drawing: dict | None = None   # {"elements": [...]} from Excalidraw


def _check_key(key: str) -> None:
    if not KEY_RE.match(key):
        raise HTTPException(status_code=400, detail="Bad problem key.")


@router.get("/status")
def status():
    """Lets the page show 'Run' or 'Code runner not set up yet'."""
    return {"runner": code_runner.is_configured(), "languages": list(code_runner.LANGUAGES)}


@router.post("/run")
def run(body: RunIn, user: dict = Depends(require_user)):
    if body.language not in code_runner.LANGUAGES:
        raise HTTPException(status_code=400, detail="Pick Python, C++, Java or JavaScript.")
    runs_left = check_daily_runs(user["id"])
    try:
        result = code_runner.run_code(body.language, body.code, body.stdin)
    except code_runner.NotConfigured as err:
        raise HTTPException(status_code=503, detail=str(err))
    except code_runner.RunnerError as err:
        raise HTTPException(status_code=502, detail=str(err))
    with get_db() as db:
        db.execute(
            "INSERT INTO code_runs (user_id, language, ok, created_at) VALUES (?, ?, ?, ?)",
            (user["id"], body.language, int(result["ok"]), now()),
        )
    result["runs_left"] = runs_left - 1
    return result


@router.get("/work/{key}")
def load_work(key: str, user: dict = Depends(require_user)):
    _check_key(key)
    with get_db() as db:
        row = db.execute(
            "SELECT title, language, code, drawing_json, updated_at FROM workspaces WHERE user_id = ? AND problem_key = ?",
            (user["id"], key),
        ).fetchone()
    if not row:
        return {"found": False}
    return {
        "found": True, "title": row["title"], "language": row["language"], "code": row["code"],
        "drawing": json.loads(row["drawing_json"]) if row["drawing_json"] else None,
        "updated_at": row["updated_at"],
    }


@router.put("/work/{key}")
def save_work(key: str, body: WorkIn, user: dict = Depends(require_user)):
    """Save code and/or drawing. Fields you leave out keep their old value."""
    _check_key(key)
    if body.language is not None and body.language not in code_runner.LANGUAGES:
        raise HTTPException(status_code=400, detail="Unknown language.")
    drawing_json = None
    if body.drawing is not None:
        drawing_json = json.dumps(body.drawing, separators=(",", ":"))
        if len(drawing_json) > MAX_DRAWING_BYTES:
            raise HTTPException(status_code=413, detail="Drawing is too big to save. Remove some shapes or images.")
    with get_db() as db:
        db.execute(
            "INSERT INTO workspaces (user_id, problem_key, title, language, code, drawing_json, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, problem_key) DO UPDATE SET"
            "   title = excluded.title,"
            "   language = COALESCE(excluded.language, workspaces.language),"
            "   code = COALESCE(excluded.code, workspaces.code),"
            "   drawing_json = COALESCE(excluded.drawing_json, workspaces.drawing_json),"
            "   updated_at = excluded.updated_at",
            (user["id"], key, body.title.strip(), body.language, body.code, drawing_json, now()),
        )
    return {"ok": True, "updated_at": now()}
