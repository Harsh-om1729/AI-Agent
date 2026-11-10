"""Teacher feedback on the student's own code: POST /api/dsa/feedback/{id}. Fake AI, no real calls."""
import functools
import json

import pytest
from fastapi.testclient import TestClient

from app.db import get_db, now
from app.llm.client import call_llm
from app.llm.prompts import teacher_feedback
from app.main import app
from app.routers import questions as questions_router
from tests.test_llm_client import FakeSend
from tests.test_rag import ANAGRAM, GROQ, SIGNUP, insert

SOLUTION = "counts = [0] * 26\nfor ch in s:\n    counts[ord(ch) - ord('a')] += 1\nprint('true')\n"
STUDENT = "s, t = input().split()\nprint('true' if set(s) == set(t) else 'false')\n"
GOOD = {"verdict": "rethink", "good": "You read both strings correctly.",
        "missed": "set(s) forgets how many times a letter comes. 'aab' and 'abb' look the same to it.",
        "next": "Think of a way to keep a count for every letter.", "ask": "What does set('aab') give you?"}
Q = {**ANAGRAM, "solution": {**ANAGRAM["solution"], "code": SOLUTION}}


@pytest.fixture
def client(monkeypatch):
    with get_db() as db:
        insert(db, Q)
    with TestClient(app) as c:
        c.script = lambda *replies: _script(monkeypatch, replies)
        yield c


def _script(monkeypatch, replies):
    fake = FakeSend({"groq": [r if isinstance(r, (str, Exception)) else json.dumps(r) for r in replies]})
    monkeypatch.setattr(questions_router, "call_llm", functools.partial(call_llm, providers=[GROQ], send=fake))
    return fake


def ask(c, **over):
    return c.post("/api/dsa/feedback/arr-freq-01", json={"language": "python", "code": STUDENT, **over})


def test_checker_blocks_leaked_solution_and_bad_shape():
    check = teacher_feedback.make_validator(SOLUTION, STUDENT)
    check(dict(GOOD))
    bad = [{**GOOD, "verdict": "great"}, {**GOOD, "good": ""}, {**GOOD, "missed": "x" * 321},
           {**GOOD, "next": "Write: counts[ord(ch) - ord('a')] += 1"}, {**GOOD, "next": "```python\nx\n```"}]
    for b in bad:
        with pytest.raises(ValueError):
            check(b)
    # a line the student already wrote themselves is not a leak
    teacher_feedback.make_validator(SOLUTION, SOLUTION)({**GOOD, "missed": "Look at counts[ord(ch) - ord('a')] += 1 again."})


def test_feedback_needs_login_real_question_and_some_code(client):
    client.script(GOOD)
    assert ask(client).status_code == 401
    client.post("/api/auth/signup", json=SIGNUP)
    assert client.post("/api/dsa/feedback/nope", json={"code": STUDENT}).status_code == 404
    assert ask(client, code="x = 1").status_code == 422


def test_feedback_reads_the_students_code_and_gives_xp_once(client):
    fake = client.script(GOOD, {**GOOD, "ask": "Second time?"})
    client.post("/api/auth/signup", json=SIGNUP)
    r = ask(client).json()
    assert r["verdict"] == "rethink" and "set(s)" in r["missed"] and r["ask"].endswith("?")
    assert r["tested"] is False and r["xp_earned"] == 3 and r["doubts_left"] == 19
    sent = " ".join(fake.calls[0][1])
    assert "set(s) == set(t)" in sent and "Use an array of 26" in sent and "has not run the tests" in sent
    for secret in ("SECRET_HIDDEN", "BRUTE_CODE_LINE", "Secretname", "asha.private"):
        assert secret not in sent
    assert ask(client, code=STUDENT + "# v2\n").json()["xp_earned"] == 0


def test_feedback_uses_our_saved_test_result_not_the_browsers(client):
    fake = client.script(GOOD, GOOD)
    client.post("/api/auth/signup", json=SIGNUP)
    failed = {"input": "aab abb", "expected": "false", "got": "true"}
    ask(client, failed=failed)                                   # no saved run yet: the browser's "failed" is ignored
    assert "aab abb" not in " ".join(fake.calls[0][1])
    with get_db() as db:
        uid = db.execute("SELECT id FROM users").fetchone()["id"]
        db.execute("INSERT INTO submissions (user_id, question_id, kind, passed, total, created_at) VALUES (?, 'arr-freq-01', 'submit', 4, 6, ?)", (uid, now()))
    r = ask(client, code=STUDENT + "# again\n", failed=failed).json()
    sent = " ".join(fake.calls[1][1])
    assert r["tested"] is True and "4 of 6 hidden tests passed" in sent and "'aab abb'" in sent


def test_leaky_reply_is_sent_back_to_the_ai_to_fix(client):
    leak = {**GOOD, "next": "Just write counts[ord(ch) - ord('a')] += 1"}
    fake = client.script(leak, GOOD)
    client.post("/api/auth/signup", json=SIGNUP)
    r = ask(client).json()
    assert r["next"] == GOOD["next"] and len(fake.calls) == 2    # self-fix loop asked again


def test_feedback_shares_the_daily_limit_and_handles_ai_problems(client, monkeypatch):
    client.post("/api/auth/signup", json=SIGNUP)
    assert ask(client).status_code == 503                        # no API key (conftest removed them)
    client.script(RuntimeError("rate limit"))
    assert ask(client).status_code == 502
    monkeypatch.setattr(questions_router, "DOUBTS_PER_DAY", 1)
    client.script(GOOD, GOOD)
    assert ask(client).status_code == 200
    assert ask(client, code=STUDENT + "# more\n").status_code == 429
