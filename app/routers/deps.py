"""Shared helpers for routes: who is logged in?"""
from fastapi import HTTPException, Request

from app import config
from app.db import get_db
from app.services.auth import user_from_token


def optional_user(request: Request) -> dict | None:
    with get_db() as db:
        row = user_from_token(db, request.cookies.get(config.COOKIE_NAME))
    return dict(row) if row else None


def require_user(request: Request) -> dict:
    user = optional_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please log in first.")
    return user
