"""RAG over the revision problem list: problem chunks, source filter, and POST /api/revise/{id}/ask.
No model download, no real AI (bag-of-words fake embed + fake provider)."""
import functools
import json

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.llm.client import call_llm
from app.main import app
from app.rag.search import search, sources
from app.routers import memory as memory_router
from scripts import problems as problems_script
from scripts.build_index import build_index, make_problem_chunks
from tests.test_llm_client import FakeSend
from tests.test_rag import ANAGRAM, GROQ, SIGNUP, bow_embed, insert

ANSWER = json.dumps({"answer": "Example: [2,7], target 9. Look for 9-2=7 in the map before you store 2.", "found": True})


@pytest.fixture
def indexed():
    with get_db() as db:
        problems_script.seed(db, problems_script.ROOT)
        insert(db, ANAGRAM)                                   # one guided question too
        n_problems = db.execute("SELECT COUNT(*) AS n FROM problems WHERE checked = 1").fetchone()["n"]
        assert build_index(db, embed_fn=bow_embed) == 3 + 2 * n_problems
    return n_problems


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setattr(memory_router, "search", functools.partial(search, embed_fn=bow_embed))

    def script(*replies):
        fake = FakeSend({"groq": list(replies)})
        monkeypatch.setattr(memory_router, "call_llm", functools.partial(call_llm, providers=[GROQ], send=fake))
        return fake
    return script


@pytest.fixture
def client(indexed, ai):
    with TestClient(app) as c:
        c.post("/api/auth/signup", json=SIGNUP)
        yield c


def add(c, pid="two-sum"):
    return c.post("/api/my/problems", json={"problem_id": pid, "rating": "easy"}).json()["id"]


# ---------- chunks + search ----------

def test_problem_chunks_have_summary_and_key_points_but_no_quiz_answers():
    p = {"title": "Two Sum", "topic": "Arrays & Hashing", "pattern": "Complement lookup", "difficulty": "Easy",
         "summary": "Find two positions.", "key_points": ["hash map", "O(n) time"], "recall": {"complexity": "SECRET_ANSWER"}}
    chunks = make_problem_chunks(p)
    assert [c["kind"] for c in chunks] == ["overview", "key_points"]
    assert chunks[0]["text"] == "Two Sum (Arrays & Hashing > Complement lookup, Easy). Find two positions."
    assert chunks[1]["text"].endswith("Pattern: Complement lookup. Key points: hash map; O(n) time")
    assert "SECRET_ANSWER" not in " ".join(c["text"] for c in chunks)


def test_index_has_both_sources_and_is_safe_to_rerun(indexed):
    with get_db() as db:
        assert build_index(db, embed_fn=bow_embed) == 3 + 2 * indexed
        rows = db.execute("SELECT question_id, problem_id FROM chunks").fetchall()
        assert sum(1 for r in rows if r["problem_id"]) == 2 * indexed and sum(1 for r in rows if r["question_id"]) == 3
        assert all(bool(r["question_id"]) != bool(r["problem_id"]) for r in rows)      # exactly one source each
        db.execute("UPDATE problems SET checked = 0 WHERE id = 'two-sum'")               # unchecked -> its chunks go
        build_index(db, embed_fn=bow_embed)
        assert not db.execute("SELECT 1 FROM chunks WHERE problem_id = 'two-sum'").fetchone()


def test_search_finds_the_problem_and_filters_by_source(indexed):
    with get_db() as db:
        hits = search(db, "two sum hash map complement target", k=4, embed_fn=bow_embed)
        assert hits[0]["problem_id"] == "two-sum" and hits[0]["question_id"] is None
        assert sources(db, hits)[0] == {"kind": "problem", "id": "two-sum", "title": "Two Sum"}
        only_q = search(db, "two sum hash map", k=10, embed_fn=bow_embed, source="questions")
        assert only_q and all(h["question_id"] and not h["problem_id"] for h in only_q)
        only_p = search(db, "anagram letters", k=10, embed_fn=bow_embed, source="problems")
        assert only_p and all(h["problem_id"] for h in only_p)


# ---------- the endpoint ----------

def test_ask_answers_from_this_problem_and_related_notes(client, ai):
    fake = ai(ANSWER, ANSWER)
    up = add(client)
    r = client.post(f"/api/revise/{up}/ask", json={"doubt": "why check before storing x in the hash map?"}).json()
    assert r["found"] is True and "9-2=7" in r["answer"]
    assert r["sources"][0] == {"title": "Two Sum", "kind": "this problem"}
    assert r["xp_earned"] == 2 and r["doubts_left"] == 19
    sent = " ".join(fake.calls[0][1])
    assert "1. Two Sum (Arrays & Hashing > Complement lookup)" in sent          # its own notes always come first
    assert sent.count("Two Sum (Arrays & Hashing") == 1                          # own chunks not repeated from search
    assert "why check before storing x" in sent
    for secret in ("Secretname", "asha.private", "pattern_options", "complexity_options"):
        assert secret not in sent
    r2 = client.post(f"/api/revise/{up}/ask", json={"doubt": "what does O(n) space mean here?"})
    assert r2.status_code == 200 and r2.json()["xp_earned"] == 0                # XP once per problem


def test_ask_rules(client, ai):
    ai(ANSWER)
    up = add(client)
    assert client.post(f"/api/revise/{up}/ask", json={"doubt": "why"}).status_code == 422
    assert client.post(f"/api/revise/{up}/ask", json={"doubt": "x" * 301}).status_code == 422
    assert client.post("/api/revise/99999/ask", json={"doubt": "why a hash map?"}).status_code == 404
    with TestClient(app) as other:                                                # not logged in
        assert other.post(f"/api/revise/{up}/ask", json={"doubt": "why a hash map?"}).status_code == 401


def test_not_covered_and_failures(client, ai):
    up = add(client)
    ai(json.dumps({"answer": "I don't have notes on this yet.", "found": False}))
    r = client.post(f"/api/revise/{up}/ask", json={"doubt": "how does Dijkstra work?"}).json()
    assert r["found"] is False and r["sources"] == []
    ai(RuntimeError("rate limit"))
    assert client.post(f"/api/revise/{up}/ask", json={"doubt": "why a hash map here?"}).status_code == 502


def test_no_key_is_503(indexed, monkeypatch):
    monkeypatch.setattr(memory_router, "search", functools.partial(search, embed_fn=bow_embed))
    with TestClient(app) as c:                                                    # real call_llm, conftest removed keys
        c.post("/api/auth/signup", json=SIGNUP)
        up = add(c)
        r = c.post(f"/api/revise/{up}/ask", json={"doubt": "why a hash map here?"})
    assert r.status_code == 503 and "key points" in r.json()["detail"]


def test_works_without_the_embedding_model(client, monkeypatch, ai):
    fake = ai(ANSWER)
    def broken(*a, **k):
        raise RuntimeError("fastembed missing")
    monkeypatch.setattr(memory_router, "search", broken)
    up = add(client)
    r = client.post(f"/api/revise/{up}/ask", json={"doubt": "why a hash map here?"}).json()
    assert r["found"] is True and r["sources"] == [{"title": "Two Sum", "kind": "this problem"}]
    assert "1. Two Sum" in " ".join(fake.calls[0][1])


def test_literal_newlines_from_the_model_become_real_ones(client, ai):
    ai(json.dumps({"answer": "Line one.\\nLine two.", "found": True}))
    up = add(client)
    r = client.post(f"/api/revise/{up}/ask", json={"doubt": "why a hash map here?"}).json()
    assert r["answer"] == "Line one.\nLine two."
