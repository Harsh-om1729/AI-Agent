"""/api/auth/*: sign up, log in, log out, who am I."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app import config
from app.db import get_db
from app.routers.deps import optional_user
from app.services import auth, xp

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SignupIn(BaseModel):
    name: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        config.COOKIE_NAME, token,
        max_age=config.SESSION_DAYS * 24 * 3600,
        httponly=True, samesite="lax", secure=config.COOKIE_SECURE,
    )


def _me(db, user_id: int) -> dict:
    user = db.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()
    return {"user": dict(user), "progress": xp.progress(db, user_id)}


@router.post("/signup")
def signup(body: SignupIn, response: Response):
    with get_db() as db:
        try:
            user_id = auth.create_user(db, body.name, body.email, body.password)
        except auth.AuthError as err:
            code = 409 if "already" in str(err) else 400
            raise HTTPException(status_code=code, detail=str(err))
        _set_cookie(response, auth.create_session(db, user_id))
        return _me(db, user_id)


@router.post("/login")
def login(body: LoginIn, response: Response):
    with get_db() as db:
        try:
            user_id = auth.authenticate(db, body.email, body.password)
        except auth.AuthError as err:
            raise HTTPException(status_code=401, detail=str(err))
        _set_cookie(response, auth.create_session(db, user_id))
        return _me(db, user_id)


@router.post("/logout")
def logout(request: Request, response: Response):
    with get_db() as db:
        auth.delete_session(db, request.cookies.get(config.COOKIE_NAME))
    response.delete_cookie(config.COOKIE_NAME)
    return {"ok": True}


@router.get("/me")
def me(user: dict | None = Depends(optional_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in.")
    with get_db() as db:
        return _me(db, user["id"])
