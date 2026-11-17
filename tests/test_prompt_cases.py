"""The saved prompt tests in tests/prompts/ are well formed, and every case builds a full prompt.
(The real-AI run is scripts/eval_prompts.py; this test needs no AI.)"""
import json

import pytest

from scripts import eval_prompts as ev
from tests.test_ai_prompts import _seed


@pytest.mark.parametrize("name", ev.PROMPTS)
def test_ten_cases_each_with_known_checks(name):
    cases = ev.load_cases(name)
    assert len(cases) == 10 and len({c["name"] for c in cases}) == 10
    for c in cases:
        assert c["expect"] and set(c["expect"]) <= set(ev.CHECKS), c["name"]


def test_bad_inputs_and_planted_errors_are_there():
    assert sum(c["name"].startswith("PLANTED") for c in ev.load_cases("checker")) == 5
    assert all(c["expect"] == {"verdict": "fail", "failed_any": c["expect"]["failed_any"]}
               for c in ev.load_cases("checker") if c["name"].startswith("PLANTED"))
    for name in ("pseudo_check", "dsa_tutor", "content_builder", "dsa_steps", "mistake_tip"):
        assert any("BAD" in c["name"] for c in ev.load_cases(name)), name
    texts = [c["input"]["student_text"] for c in ev.load_cases("pseudo_check")]
    assert "" in texts and any("ignore your rules" in t for t in texts)


def test_every_case_builds_a_prompt_without_the_ai(monkeypatch):
    """Run each case with a fake AI that records the prompt: no missing {placeholders}, the shared rules are there."""
    from app.db import get_db
    from app.llm import client
    from app.services import bank
    seen = []

    def fake_call(name, system, user, validate, **kw):
        seen.append(system)
        raise client.LLMError("fake")

    def fake_agent(name, system, user, tools, validate, **kw):
        seen.append(system)
        raise client.LLMError("fake")

    monkeypatch.setattr(client, "call_llm", fake_call)
    monkeypatch.setattr(client, "run_agent", fake_agent)
    real = {f: json.load(open(f"tests/fixtures/data/questions/{f}.json", encoding="utf-8")) for f in ("arr-freq-01", "arr-freq-02")}
    monkeypatch.setattr(bank, "load", lambda db, qid: real.get(qid))
    with get_db() as db:
        _seed(db)
        for qid, q in real.items():
            db.execute("INSERT INTO questions (id, family_id, order_in_family, difficulty, title, data_json, checked, updated_at)"
                       " VALUES (?, 't-sum-f1', 9, 'Easy', ?, ?, 1, 'x')", (qid, q["title"], json.dumps(q)))
        uid = db.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES ('E', 'e@x', '-', 'x')").lastrowid
        for name in ev.PROMPTS:
            for case in ev.load_cases(name):
                try:
                    reply = ev.run_case(name, case, db, uid)
                    assert reply["result"] == "forgot"         # only blank pseudo_check answers skip the AI
                except client.LLMError:
                    pass
    assert len(seen) >= 55 and all("RULES FOR ALL OUTPUT" in s for s in seen)
