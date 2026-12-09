"""Home screen: time tracking, progress report, today's mission, votes."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.services import home, xp

SIGNUP = {"name": "Meera", "email": "meera@example.com", "password": "secret123"}
STEPS = [{"used_hint": False}] * 5


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _uid():
    with get_db() as db:
        return db.execute("SELECT id FROM users").fetchone()["id"]


def _backdate(title, days_ago):
    """Pretend a problem was solved some days ago (attempts are stored in UTC)."""
    when = (date.today() - timedelta(days=days_ago)).isoformat() + "T06:00:00+00:00"
    with get_db() as db:
        db.execute("UPDATE attempts SET created_at = ? WHERE title = ?", (when, title))


def test_home_needs_login(client):
    for path in ("/api/home/progress", "/api/dsa/today", "/api/home/vote"):
        assert client.get(path).status_code == 401
    assert client.post("/api/time/ping", json={"seconds": 30}).status_code == 401


def test_time_ping_is_capped(client):
    client.post("/api/auth/signup", json=SIGNUP)
    client.post("/api/time/ping", json={"seconds": 30})
    r = client.post("/api/time/ping", json={"seconds": 600})          # 600 s claimed, only 60 s counted
    assert r.json()["today_minutes"] == round(90 / 60)
    with get_db() as db:
        assert db.execute("SELECT seconds FROM time_log").fetchone()["seconds"] == 90
        for _ in range(5):
            home.log_time(db, _uid(), 60)
        db.execute("UPDATE time_log SET seconds = ?", (home.MAX_DAY_SECONDS - 10,))
        assert home.log_time(db, _uid(), 60) == home.MAX_DAY_SECONDS   # never more than 16 h a day


def test_progress_report_counts_week_and_today(client):
    client.post("/api/auth/signup", json=SIGNUP)
    client.post("/api/dsa/attempt", json={"title": "Two Sum", "steps": STEPS})
    client.post("/api/dsa/attempt", json={"title": "Old One", "steps": STEPS})
    _backdate("Old One", 10)                                             # outside the 7-day window
    with get_db() as db:
        home.log_time(db, _uid(), 60)
        home.log_time(db, _uid(), 60, on=xp.today() - timedelta(days=2))
    r = client.get("/api/home/progress").json()
    assert r["solved_total"] == 2 and r["solved_week"] == 1 and r["solved_today"] == 1
    assert r["today_minutes"] == 1 and r["week_minutes"] == 2
    assert len(r["last7"]) == 7 and r["last7"][-1]["day"] == xp.today().isoformat()
    assert r["streak"]["current"] == 1


def test_mission_for_a_new_student(client):
    client.post("/api/auth/signup", json=SIGNUP)
    m = client.get("/api/dsa/today").json()
<<<<<<< HEAD
    assert m["tasks"][0]["kind"] == "memory" and m["tasks"][0]["title"] == "Tick the problems you already solved"   # revision-first
    rest = [t for t in m["tasks"] if t["kind"] != "memory"]
    assert [t["kind"] for t in rest] == ["new", "new"] and rest[0].get("demo") is True
=======
    assert [t["kind"] for t in m["tasks"]] == ["new", "new"] and m["tasks"][0].get("demo") is True
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    assert m["done"] == 0


def test_mission_revises_old_problems_and_ticks(client):
    client.post("/api/auth/signup", json=SIGNUP)
    for title, ago in (("A", 5), ("B", 2), ("C", 1)):
        client.post("/api/dsa/attempt", json={"title": title, "problem_text": f"problem {title} text", "steps": STEPS})
        _backdate(title, ago)
    m = client.get("/api/dsa/today").json()
    revise = [t for t in m["tasks"] if t["kind"] == "revise"]
    assert [t["title"] for t in revise] == ["A", "B"]                  # least recently practised first
    assert revise[0]["problem_text"] == "problem A text" and m["done"] == 0

    client.post("/api/dsa/attempt", json={"title": "A", "steps": STEPS})        # revise A today
    client.post("/api/dsa/attempt", json={"title": "Brand New", "steps": STEPS})  # 1 new problem
    m = client.get("/api/dsa/today").json()
<<<<<<< HEAD
    assert [(t["title"], t["done"]) for t in m["tasks"] if t["kind"] != "memory"] == [("A", True), ("B", False), ("Solve 1 new problem", True)]
=======
    assert [(t["title"], t["done"]) for t in m["tasks"]] == [("A", True), ("B", False), ("Solve 1 new problem", True)]
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    assert m["done"] == 2 and m["all_done"] is False


def test_vote(client):
    client.post("/api/auth/signup", json=SIGNUP)
    assert client.post("/api/home/vote", json={"module": "aptitude"}).json()["counts"]["aptitude"] == 1
    r = client.post("/api/home/vote", json={"module": "interview"}).json()         # change of mind
    assert r["mine"] == "interview" and r["counts"]["aptitude"] == 0
    assert client.post("/api/home/vote", json={"module": "cooking"}).status_code == 400
