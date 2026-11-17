"""Notes (question / pattern / My Sheet / pasted problem) and the spaced recall quiz."""
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.services import revision, xp

SIGNUP = {"name": "Asha", "email": "asha@example.com", "password": "secret123"}
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def client():
    with TestClient(app) as c:
        c.post("/api/auth/signup", json=SIGNUP)
        yield c


def _uid():
    with get_db() as db:
        return db.execute("SELECT id FROM users").fetchone()["id"]


def test_notes_save_read_and_share_with_sheet(client):
    for key in ("q:arr-freq-01", "p:arr-freq", "w:two-sum-abc123"):
        assert client.post("/api/dsa/notes", json={"key": key, "body": f"  **trick** for {key}  "}).json()["body"] == f"**trick** for {key}"
    got = client.get("/api/dsa/notes", params={"keys": "q:arr-freq-01,p:arr-freq,q:arr-freq-02"}).json()["notes"]
    assert set(got) == {"q:arr-freq-01", "p:arr-freq"}
    # the same note shows on the Sheet tracker
    item = client.get("/api/dsa/sheets/ours").json()["topics"][0]["items"][0]
    assert item["key"] == "q:arr-freq-01" and item["note"] == "**trick** for q:arr-freq-01"
    assert item["status"] == "todo"                       # writing a note doesn't tick it
    # empty body deletes
    client.post("/api/dsa/notes", json={"key": "p:arr-freq", "body": "   "})
    assert client.get("/api/dsa/notes", params={"keys": "p:arr-freq"}).json()["notes"] == {}
    for bad in ("p:nope", "q:nope", "m:999", "w:Bad Key!", "x:1"):
        assert client.post("/api/dsa/notes", json={"key": bad, "body": "x"}).status_code == 404


def test_notes_need_login():
    with TestClient(app) as c:
        assert c.get("/api/dsa/notes").status_code == 401
        assert c.get("/api/dsa/quiz").status_code == 401


def test_quiz_empty_until_something_is_done(client):
    q = client.get("/api/dsa/quiz").json()
    assert q == {"questions": [], "due": 0, "pool": 0}


def test_quiz_pattern_question_moves_the_box(client):
    client.post("/api/dsa/progress", json={"key": "q:arr-freq-01", "status": "done"})
    q = client.get("/api/dsa/quiz").json()
    assert q["due"] == 1 and len(q["questions"]) == 1
    one = q["questions"][0]
    assert one["kind"] == "pattern" and len(one["options"]) == 3 and "Frequency count" in one["options"]
    assert "answer" not in one                                       # the page never gets the answer up front

    wrong = next(o for o in one["options"] if o != "Frequency count")
    r = client.post("/api/dsa/quiz/answer", json={"qid": one["qid"], "choice": wrong}).json()
    assert not r["correct"] and r["answer"] == "Frequency count" and r["xp_earned"] == 0
    assert r["next_on"] == (xp.today() + timedelta(days=1)).isoformat()          # wrong -> tomorrow

    r = client.post("/api/dsa/quiz/answer", json={"qid": one["qid"], "choice": "frequency  COUNT"}).json()
    assert r["correct"] and r["xp_earned"] == revision.XP_RIGHT
    with get_db() as db:
        assert revision.due_count(db, _uid()) == 0
        db.execute("UPDATE recall SET due_on = ?", ((xp.today() - timedelta(days=1)).isoformat(),))
        assert revision.due_count(db, _uid()) == 1                               # comes back when due
    assert client.post("/api/dsa/quiz/answer", json={"qid": "pattern|q:nope", "choice": "x"}).status_code == 404
    assert client.post("/api/dsa/quiz/answer", json={"qid": "hack|q:arr-freq-01", "choice": "x"}).status_code == 404


def test_quiz_from_my_note_and_time_question(client):
    import scripts.seed_db as seed_db
    with get_db() as db:
        seed_db.seed(db, ROOT / "tests" / "fixtures")   # test copies of the old questions (have solution.time)
    client.post("/api/dsa/sheets/mine", json={"links": "https://leetcode.com/problems/min-stack/", "topic": "Stack"})
    key = client.get("/api/dsa/sheets/mine").json()["topics"][0]["items"][0]["key"]
    client.post("/api/dsa/notes", json={"key": key, "body": "keep a second stack of minimums"})
    client.post("/api/dsa/progress", json={"key": "q:arr-freq-01", "status": "done"})
    with get_db() as db:
        quiz = revision.make_quiz(db, _uid(), seed=1)
    kinds = {q["qid"].split("|")[1]: q for q in quiz["questions"]}
    note_q = kinds[key]
    assert note_q["kind"] == "note" and "second stack" in note_q["prompt"] and "Min Stack" in note_q["options"]
    assert client.post("/api/dsa/quiz/answer", json={"qid": note_q["qid"], "choice": "Min Stack"}).json()["correct"]
    r = client.post("/api/dsa/quiz/answer", json={"qid": "time|q:arr-freq-01", "choice": "O(n)"}).json()
    assert r["correct"] and "space" in r["explain"]


def test_mission_shows_recall_when_due(client):
    client.post("/api/dsa/progress", json={"key": "q:arr-freq-01", "status": "done"})
    tasks = client.get("/api/dsa/today").json()["tasks"]
    assert any(t["kind"] == "recall" and not t["done"] for t in tasks)
    client.post("/api/dsa/quiz/answer", json={"qid": "pattern|q:arr-freq-01", "choice": "Frequency count"})
    tasks = client.get("/api/dsa/today").json()["tasks"]
    assert any(t["kind"] == "recall" and t["done"] for t in tasks)


def test_recall_xp_cap(client):
    keys = ["q:arr-freq-01", "q:arr-freq-02", "q:arr-freq-03"]
    for k in keys:
        client.post("/api/dsa/progress", json={"key": k, "status": "done"})
    with get_db() as db:
        db.execute("INSERT INTO xp_events (user_id, amount, reason, created_at) VALUES (?, ?, ?, datetime('now'))",
                   (_uid(), revision.XP_PER_DAY, f"recall:{xp.today().isoformat()}:filler"))
    r = client.post("/api/dsa/quiz/answer", json={"qid": "pattern|q:arr-freq-02", "choice": "Frequency count"}).json()
    assert r["correct"] and r["xp_earned"] == 0 and r["capped"]
