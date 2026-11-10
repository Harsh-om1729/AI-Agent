"""The study method: revisit hard problems after 1, 3, 7 days; notebook of mistakes and patterns; brute force data."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.llm.prompts import dsa_steps
from app.main import app
from app.services import home, method, xp

SIGNUP = {"name": "Meera", "email": "meera@example.com", "password": "secret123"}
STEPS = [{"used_hint": False}] * 5
HARD = {"key": "w:two-sum-abc", "title": "Two Sum", "hard": True}


@pytest.fixture
def client():
    with TestClient(app) as c:
        c.post("/api/auth/signup", json=SIGNUP)
        yield c


def _uid():
    with get_db() as db:
        return db.execute("SELECT id FROM users").fetchone()["id"]


def test_method_needs_login():
    with TestClient(app) as c:
        assert c.post("/api/dsa/revisit", json=HARD).status_code == 401
        assert c.get("/api/dsa/notebook").status_code == 401
        assert c.post("/api/dsa/mistakes", json={"body": "forgot n = 0"}).status_code == 401


def test_hard_problem_comes_back_after_1_3_7_days(client):
    r = client.post("/api/dsa/revisit", json=HARD).json()
    today = xp.today()
    assert r["planned"] and r["dates"] == [(today + timedelta(days=d)).isoformat() for d in (1, 3, 7)]
    uid, key = _uid(), HARD["key"]
    with get_db() as db:
        assert method.mark_done(db, uid, key, on=today) is None                      # not due yet: early practice doesn't count
        assert not method.for_mission(db, uid, today)
        day1 = today + timedelta(days=1)
        assert [v["title"] for v in method.for_mission(db, uid, day1)] == ["Two Sum"]
        assert method.mark_done(db, uid, key, on=day1) == {"stage": 1, "of": 3, "mastered": False,
                                                            "next_on": (today + timedelta(days=3)).isoformat()}
        assert method.mark_done(db, uid, key, on=day1) is None                       # once a day
        assert method.for_mission(db, uid, day1)[0]["done"]                           # ticked in today's mission
        day4 = today + timedelta(days=4)                                              # a day late: still counts
        assert method.mark_done(db, uid, key, on=day4)["next_on"] == (day4 + timedelta(days=4)).isoformat()
        last = method.mark_done(db, uid, key, on=day4 + timedelta(days=4))
        assert last["mastered"] and not method.for_mission(db, uid, day4 + timedelta(days=9))


def test_easy_removes_the_plan_and_bad_keys_are_refused(client):
    client.post("/api/dsa/revisit", json=HARD)
    assert client.post("/api/dsa/revisit", json={**HARD, "hard": False}).json() == {"planned": False, "dates": []}
    with get_db() as db:
        assert method.all_revisits(db, _uid()) == []
    assert client.post("/api/dsa/revisit", json={**HARD, "key": "q:not-a-question"}).status_code == 404
    assert client.post("/api/dsa/revisit", json={**HARD, "key": "zz:bad"}).status_code == 404


def test_solving_again_on_the_due_day_counts_and_shows_in_mission(client):
    client.post("/api/dsa/revisit", json={**HARD, "problem_text": "Find two numbers that add to target."})
    uid = _uid()
    with get_db() as db:   # pretend it was marked hard yesterday
        db.execute("UPDATE revisits SET due_on = ?", (xp.today().isoformat(),))
        m = home.today_mission(db, uid)
    first = [t for t in m["tasks"] if t["kind"] != "memory"][0]
    assert first["kind"] == "revisit" and first["title"] == "Two Sum" and not first["done"]
    r = client.post("/api/dsa/attempt", json={"title": "Two Sum", "problem_key": "two-sum-abc", "steps": STEPS}).json()
    assert r["revisit"]["stage"] == 1
    with get_db() as db:
        task = [t for t in home.today_mission(db, uid)["tasks"] if t["kind"] != "memory"][0]
    assert task["kind"] == "revisit" and task["done"]


def test_mistakes_notebook_and_xp(client):
    r = client.post("/api/dsa/mistakes", json={"body": "  forgot   the empty list ", "key": "w:two-sum-abc", "title": "Two Sum"}).json()
    assert r["mistake"]["body"] == "forgot the empty list" and r["xp_earned"] == method.XP_MISTAKE
    again = client.post("/api/dsa/mistakes", json={"body": "used i twice", "key": "w:two-sum-abc", "title": "Two Sum"}).json()
    assert again["xp_earned"] == 0                                                    # XP once per problem
    assert client.post("/api/dsa/mistakes", json={"body": "off by one in loops"}).json()["xp_earned"] == method.XP_MISTAKE
    assert client.post("/api/dsa/mistakes", json={"body": "x", "title": "T"}).status_code == 422
    nb = client.get("/api/dsa/notebook").json()
    assert [m["body"] for m in nb["mistakes"]] == ["off by one in loops", "used i twice", "forgot the empty list"]
    assert nb["patterns"] and all("note" in p for t in nb["patterns"] for p in t["patterns"])
    only = client.get("/api/dsa/mistakes?key=w:two-sum-abc").json()["mistakes"]
    assert len(only) == 2
    mid = only[0]["id"]
    assert client.delete(f"/api/dsa/mistakes/{mid}").json() == {"ok": True}
    assert client.delete(f"/api/dsa/mistakes/{mid}").status_code == 404


def test_pattern_note_shows_in_notebook(client):
    nb = client.get("/api/dsa/notebook").json()
    pid = nb["patterns"][0]["patterns"][0]["id"]
    client.post("/api/dsa/notes", json={"key": "p:" + pid, "body": "need counts? use a map"})
    nb = client.get("/api/dsa/notebook").json()
    assert nb["patterns"][0]["patterns"][0]["note"] == "need counts? use a map" and nb["pattern_notes"] == 1


def test_custom_pattern_in_problem_and_notebook(client):
    # Direct custom pattern note in Notebook
    assert client.post("/api/dsa/notes", json={"key": "p:cu-digit-dp", "body": "memoize tight bound"}).status_code == 200
    assert client.post("/api/dsa/notes", json={"key": "p:nope", "body": "bad"}).status_code == 404

    # Custom problem with a user-typed pattern (no AI key needed: falls back to user lines + keeps user pattern)
    r = client.post("/api/my/problems/custom", json={
        "title": "Range Sum Query Mutable",
        "link": "https://leetcode.com/problems/range-sum-query-mutable/",
        "approach": "Use a binary indexed tree for prefix sums and point updates.",
        "rating": "easy",
        "topic": "Trees",
        "pattern": "Fenwick Tree",
    })
    assert r.status_code == 200
    assert r.json()["card"]["pattern"] == "Fenwick Tree"

    nb = client.get("/api/dsa/notebook").json()
    all_pats = {p["name"]: p for t in nb["patterns"] for p in t["patterns"]}
    assert "Fenwick Tree" in all_pats
    assert "Digit Dp" in all_pats and all_pats["Digit Dp"]["note"] == "memoize tight bound"


def test_brute_block_is_checked():
    base = {"title": "T", "difficulty": "Easy", "statement": "s", "example": "e",
            "steps": [{"label": "l", "question": "q", "options": ["a", "b", "c"], "answer": 1, "hint": "h", "wrong": "w", "explain": "x"}] * 5,
            "solution": {"code": "print(1)", "time": "O(n)", "space": "O(1)", "dry_run": "d"}}
    good = {"question": "Simplest?", "options": ["a", "b", "c"], "answer": "2", "hint": "h", "wrong": "w", "explain": "x",
            "time": "O(n^2)", "space": "O(1)"}
    dsa_steps.validate({**base, "brute": dict(good)})                                  # "2" is repaired to 2
    with pytest.raises(ValueError, match="brute 'time'"):
        dsa_steps.validate({**base, "brute": {**good, "time": "quadratic"}})
    with pytest.raises(ValueError, match="brute is missing 'explain'"):
        dsa_steps.validate({**base, "brute": {**good, "explain": ""}})


def test_demo_and_bank_send_the_brute_force(client):
    assert client.get("/api/dsa/demo").json()["brute"]["time"] == "O(n^2)"
