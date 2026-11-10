"""End to end through the real API: demo, sign up, save attempt, XP, streak, log in/out."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.services import xp

SIGNUP = {"name": "Asha", "email": "Asha@Example.com", "password": "secret123"}
FIVE_STEPS_ONE_HINT = [{"used_hint": False, "wrong_tries": 0}] * 4 + [{"used_hint": True, "wrong_tries": 2}]


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_home_page_loads(client):
    r = client.get("/")
    assert r.status_code == 200 and "Try Two Sum now" in r.text


def test_demo_works_without_login(client):
    r = client.get("/api/dsa/demo")
    assert r.status_code == 200 and r.json()["title"] == "Two Sum"


def test_must_log_in_to_save_or_generate(client):
    assert client.post("/api/dsa/attempt", json={"title": "x", "steps": [{}]}).status_code == 401
    assert client.post("/api/dsa/steps", json={"problem": "some long problem text"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_signup_then_attempt_is_saved_with_xp_and_streak(client):
    r = client.post("/api/auth/signup", json=SIGNUP)
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "asha@example.com"     # stored lower-case
    assert r.json()["progress"]["xp"] == 0

    r = client.post("/api/dsa/attempt", json={"title": "Two Sum", "difficulty": "Easy", "steps": FIVE_STEPS_ONE_HINT})
    assert r.status_code == 200
    body = r.json()
    assert body["xp_earned"] == 45                            # 4 x 10 + 1 x 5 (hint)
    assert body["streak_grew"] is True
    assert body["progress"]["streak"]["current"] == 1
    assert body["progress"]["solved"] == 1
    assert body["progress"]["recent"][0]["hints_used"] == 1

    with get_db() as db:
        row = db.execute("SELECT wrong_tries, xp FROM attempts").fetchone()
    assert (row["wrong_tries"], row["xp"]) == (2, 45)

    # Second problem the same day: more XP, streak stays 1, and 90 XP crosses level 2 (50).
    r = client.post("/api/dsa/attempt", json={"title": "Two Sum", "steps": FIVE_STEPS_ONE_HINT})
    assert r.json()["streak_grew"] is False and r.json()["progress"]["xp"] == 90
    assert r.json()["progress"]["level"] == 2


def test_browser_cannot_choose_its_own_xp(client):
    client.post("/api/auth/signup", json=SIGNUP)
    r = client.post("/api/dsa/attempt", json={"title": "x", "xp": 99999, "steps": [{"used_hint": False}]})
    assert r.json()["xp_earned"] == 10


def test_login_logout(client):
    client.post("/api/auth/signup", json=SIGNUP)
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401

    assert client.post("/api/auth/login", json={"email": SIGNUP["email"], "password": "wrong"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "secret123"})
    assert r.status_code == 200 and r.json()["user"]["name"] == "Asha"
    assert client.get("/api/auth/me").status_code == 200


def test_signup_errors(client):
    assert client.post("/api/auth/signup", json={**SIGNUP, "email": "not-an-email"}).status_code == 400
    assert client.post("/api/auth/signup", json={**SIGNUP, "password": "123"}).status_code == 400
    client.post("/api/auth/signup", json=SIGNUP)
    r = client.post("/api/auth/signup", json=SIGNUP)
    assert r.status_code == 409 and "Log in instead" in r.json()["detail"]


def test_password_is_not_stored_in_plain_text(client):
    client.post("/api/auth/signup", json=SIGNUP)
    with get_db() as db:
        stored = db.execute("SELECT password_hash FROM users").fetchone()["password_hash"]
    assert "secret123" not in stored and stored.startswith("pbkdf2_sha256$")


def test_streak_counts_days_in_a_row():
    with get_db() as db:
        db.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES ('a', 'a@b.co', 'x', 'now')")
        uid = 1
        assert xp.bump_streak(db, uid, date(2026, 11, 1)) is True
        assert xp.bump_streak(db, uid, date(2026, 11, 2)) is True
        assert xp.streak_info(db, uid, date(2026, 11, 2))["current"] == 2
        assert xp.streak_info(db, uid, date(2026, 11, 4))["current"] == 0     # missed a day -> shows 0
        xp.bump_streak(db, uid, date(2026, 11, 4))
        info = xp.streak_info(db, uid, date(2026, 11, 4))
        assert info["current"] == 1 and info["best"] == 2


def test_levels():
    assert xp.level_for(0) == 1 and xp.level_for(49) == 1 and xp.level_for(50) == 2
    assert xp.level_for(2300) == 11 and xp.level_for(2900) == 12
