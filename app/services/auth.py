"""Sign up, log in, sessions.

- Passwords are never stored. We store a salted PBKDF2 hash (Python built-in, no extra package).
- A session is a random token in an http-only cookie. The database keeps only its hash,
  so a leaked database cannot be used to log in.
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from app import config
from app.db import now

ITERATIONS = 200_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 6


class AuthError(ValueError):
    """Bad sign-up or log-in input. The message is safe to show the student."""


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def clean_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise AuthError("Please enter a valid email.")
    return email


def create_user(db: sqlite3.Connection, name: str, email: str, password: str) -> int:
    name = (name or "").strip()
    if not 1 <= len(name) <= 60:
        raise AuthError("Please tell us your name.")
    email = clean_email(email)
    if len(password or "") < MIN_PASSWORD:
        raise AuthError(f"Password needs at least {MIN_PASSWORD} characters.")
    if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise AuthError("This email already has an account. Log in instead.")
    cur = db.execute(
        "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (name, email, hash_password(password), now()),
    )
    return cur.lastrowid


def authenticate(db: sqlite3.Connection, email: str, password: str) -> int:
    """Return the user id, or raise AuthError with one message for every failure."""
    try:
        email = clean_email(email)
    except AuthError:
        raise AuthError("Wrong email or password.")
    row = db.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(password or "", row["password_hash"]):
        raise AuthError("Wrong email or password.")
    return row["id"]


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: sqlite3.Connection, user_id: int) -> str:
    """Return a new raw token (goes into the cookie)."""
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=config.SESSION_DAYS)
    db.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (_token_hash(token), user_id, expires.isoformat(timespec="seconds"), now()),
    )
    return token


def user_from_token(db: sqlite3.Connection, token: str | None):
    """Return the user row for a valid, unexpired token, else None."""
    if not token:
        return None
    return db.execute(
        "SELECT u.id, u.name, u.email FROM sessions s JOIN users u ON u.id = s.user_id"
        " WHERE s.token_hash = ? AND s.expires_at > ?",
        (_token_hash(token), now()),
    ).fetchone()


def delete_session(db: sqlite3.Connection, token: str | None) -> None:
    if token:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
