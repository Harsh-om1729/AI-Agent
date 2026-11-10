"""Doubt helper (RAG): chunks, search, and POST /api/dsa/ask/{id}. No model download, no real AI."""
import functools
import json
import re
import zlib

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.db import get_db, now
from app.llm.client import Provider, call_llm
from app.llm.prompts import doubt_answer
from app.main import app
from app.rag.embed import normalise
from app.rag.search import search
from app.routers import questions as questions_router
from scripts.build_index import build_index, make_chunks
from tests.test_llm_client import FakeSend

SIGNUP = {"name": "Asha Secretname", "email": "asha.private@example.com", "password": "secret123"}
GROQ = Provider("groq", "http://fake", "key", "model")
DIM = 256


def bow_embed(texts):
    """Fake embedding: bag of words hashed into 256 slots. Same words -> similar vectors."""
    out = np.zeros((len(texts), DIM), dtype=np.float32)
    for i, t in enumerate(texts):
        for w in re.findall(r"[a-z0-9]+", t.lower()):
            out[i, zlib.crc32(w.encode()) % DIM] += 1
    return normalise(out)


def question(qid, title, statement, key_points, explains):
    step = {"label": "x", "question": "q?", "options": ["a", "b", "c"], "answer": 0, "hint": "h", "wrong": "w"}
    return {"id": qid, "title": title, "topic": "Arrays & Hashing", "pattern": "Frequency count", "family": "f",
            "difficulty": "Easy", "statement": statement, "input_format": "i", "output_format": "o",
            "examples": [{"input": "ab ba", "output": "true", "why": "same letters"}],
            "tests": [{"input": "SECRET_HIDDEN_INPUT", "output": "SECRET_HIDDEN_OUTPUT"}],
            "steps": [{**step, "explain": e} for e in explains],
            "solution": {"code": "SOLUTION_CODE_LINE = 1", "time": "O(n)", "space": "O(1)", "dry_run": "d"},
            "brute_code": "BRUTE_CODE_LINE = 1", "key_points": key_points, "checked": True}


ANAGRAM = question("arr-freq-01", "Valid Anagram", "Decide if two strings have the same letters with the same counts.",
                   ["Use an array of 26 counters, one per lowercase letter", "O(n) time, O(1) space"],
                   ["Letters and counts both matter.", "Index the array by letter minus 'a'."])
INTERVALS = question("int-merge-01", "Merge Intervals", "Merge all overlapping intervals and print them sorted.",
                     ["Sort intervals by start", "Merge when the next start is inside the current end"],
                     ["Sorting puts overlaps next to each other."])


def insert(db, q, checked=1):
    db.execute("INSERT INTO questions (id, difficulty, title, data_json, checked, updated_at) VALUES (?, 'Easy', ?, ?, ?, ?)",
               (q["id"], q["title"], json.dumps(q), checked, now()))


@pytest.fixture
def seeded():
    with get_db() as db:
        insert(db, ANAGRAM)
        insert(db, INTERVALS)
        insert(db, {**ANAGRAM, "id": "not-checked-01", "title": "Draft"}, checked=0)
        assert build_index(db, embed_fn=bow_embed) == 6        # 2 checked questions x 3 chunks


@pytest.fixture
def ai(monkeypatch):
    """Point the endpoint at the fake embed + a fake AI provider. Returns a function to script replies."""
    monkeypatch.setattr(questions_router, "search", functools.partial(search, embed_fn=bow_embed))

    def script(*replies):
        fake = FakeSend({"groq": list(replies)})
        monkeypatch.setattr(questions_router, "call_llm", functools.partial(call_llm, providers=[GROQ], send=fake))
        return fake
    return script


@pytest.fixture
def client(seeded, ai):
    with TestClient(app) as c:
        yield c


def login(c):
    c.post("/api/auth/signup", json=SIGNUP)


ANSWER = json.dumps({"answer": "Example: 'ab' and 'ba'. 26 boxes, one per letter, count them.", "found": True})


# ---------- chunks + search ----------

def test_chunks_never_contain_hidden_tests_or_code(seeded):
    chunks = make_chunks(ANAGRAM)
    assert [c["kind"] for c in chunks] == ["overview", "key_points", "steps"]
    assert all(c["text"].startswith("Valid Anagram (Arrays & Hashing > Frequency count). ") for c in chunks)
    assert chunks[1]["text"].endswith("Key points: Use an array of 26 counters, one per lowercase letter; O(n) time, O(1) space")
    assert "How to think: Letters and counts both matter. Index the array by letter minus 'a'." in chunks[2]["text"]
    with get_db() as db:
        rows = db.execute("SELECT question_id, text, embedding FROM chunks").fetchall()
    blob = " ".join(r["text"] for r in rows)
    for secret in ("SECRET_HIDDEN", "SOLUTION_CODE_LINE", "BRUTE_CODE_LINE"):
        assert secret not in blob
    assert {r["question_id"] for r in rows} == {"arr-freq-01", "int-merge-01"}     # unchecked one is left out
    assert len(rows[0]["embedding"]) == DIM * 4                                     # float32 bytes


def test_build_index_is_safe_to_run_again(seeded):
    with get_db() as db:
        assert build_index(db, embed_fn=bow_embed) == 6
        assert db.execute("SELECT COUNT(*) AS n FROM chunks").fetchone()["n"] == 6


def test_search_returns_the_matching_question_first(seeded):
    with get_db() as db:
        hits = search(db, "why use an array of 26 letters?", k=4, embed_fn=bow_embed)
        assert len(hits) == 4 and hits[0]["question_id"] == "arr-freq-01"
        assert hits[0]["score"] >= hits[-1]["score"]
        assert search(db, "how do I merge overlapping intervals", embed_fn=bow_embed)[0]["question_id"] == "int-merge-01"


def test_search_with_no_chunks_is_empty():
    with get_db() as db:
        assert search(db, "anything", embed_fn=lambda t: pytest.fail("should not embed")) == []


def test_validate_answer():
    doubt_answer.validate({"answer": "ok", "found": False})
    for bad in ({"answer": "", "found": True}, {"answer": "x" * 401, "found": True}, {"answer": "ok", "found": "yes"}, {"found": True}):
        with pytest.raises(ValueError):
            doubt_answer.validate(bad)


# ---------- the endpoint ----------

def test_ask_needs_login_and_a_real_question(client, ai):
    ai(ANSWER)
    assert client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "why use an array of 26?"}).status_code == 401
    login(client)
    assert client.post("/api/dsa/ask/nope", json={"doubt": "why use an array of 26?"}).status_code == 404
    assert client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "why"}).status_code == 422          # too short
    assert client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "x" * 301}).status_code == 422      # too long


def test_ask_answers_from_our_notes_with_sources_and_xp(client, ai):
    fake = ai(ANSWER, ANSWER.replace("26 boxes", "Still 26 boxes"))
    login(client)
    r = client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "why use an array of 26?"}).json()
    assert r["found"] is True and "26 boxes" in r["answer"]
    assert r["sources"][0] == {"question_id": "arr-freq-01", "title": "Valid Anagram"}
    assert r["xp_earned"] == 2 and r["doubts_left"] == 19 and r["progress"]["xp"] == 2
    # what the AI saw: our notes + the doubt, never hidden tests, code or the student's name/email
    sent = " ".join(fake.calls[0][1])
    assert "1. Valid Anagram" in sent and "why use an array of 26?" in sent
    for secret in ("SECRET_HIDDEN", "SOLUTION_CODE_LINE", "BRUTE_CODE_LINE", "Secretname", "asha.private"):
        assert secret not in sent
    r2 = client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "what are the 26 slots for?"}).json()
    assert r2["xp_earned"] == 0                                    # XP only for the first doubt on a question


def test_found_false_passes_through(client, ai):
    ai(json.dumps({"answer": "I don't have notes on this yet.", "found": False}))
    login(client)
    r = client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "how does Dijkstra work?"}).json()
    assert r["found"] is False and r["answer"] == "I don't have notes on this yet." and r["sources"] == []


def test_daily_limit(client, ai):
    ai(*[json.dumps({"answer": f"answer {i}", "found": True}) for i in range(25)])
    login(client)
    for i in range(questions_router.DOUBTS_PER_DAY):
        assert client.post("/api/dsa/ask/arr-freq-01", json={"doubt": f"doubt number {i}"}).status_code == 200
    r = client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "one more doubt"})
    assert r.status_code == 429 and "Come back tomorrow" in r.json()["detail"]


def test_no_api_key_gives_a_friendly_message(seeded, monkeypatch):
    monkeypatch.setattr(questions_router, "search", functools.partial(search, embed_fn=bow_embed))
    with TestClient(app) as c:                                     # real call_llm, but conftest removed every key
        login(c)
        r = c.post("/api/dsa/ask/arr-freq-01", json={"doubt": "why use an array of 26?"})
    assert r.status_code == 200 and r.json()["found"] is False and "AI key" in r.json()["answer"]


def test_ai_failure_is_502(client, ai):
    ai(RuntimeError("rate limit"))
    login(client)
    assert client.post("/api/dsa/ask/arr-freq-01", json={"doubt": "why use an array of 26?"}).status_code == 502
