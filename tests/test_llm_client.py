"""call_llm with FAKE providers: fallback, self-fix loop, cache, usage log."""
import json

import pytest

from app.db import get_db
from app.llm.client import LLMError, NoProviderError, Provider, call_llm


def need_ok(data):
    if data.get("ok") is not True:
        raise ValueError("'ok' must be true")


GOOD = json.dumps({"ok": True})
A = Provider("groq", "http://fake-a", "key", "model-a")
B = Provider("gemini", "http://fake-b", "key", "model-b")


class FakeSend:
    """Replies come from a list per provider. An Exception in the list is raised (e.g. rate limit)."""

    def __init__(self, script):
        self.script = {name: list(replies) for name, replies in script.items()}
        self.calls = []

    def __call__(self, provider, messages):
        self.calls.append((provider.name, [m["content"] for m in messages]))
        reply = self.script[provider.name].pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def usage_rows():
    with get_db() as db:
        return [dict(r) for r in db.execute("SELECT provider, ok, tries FROM llm_usage ORDER BY id")]


def test_first_provider_works():
    send = FakeSend({"groq": [GOOD]})
    data, used = call_llm("t", "sys", "q", need_ok, providers=[A, B], send=send)
    assert data == {"ok": True} and used == "groq"
    assert usage_rows() == [{"provider": "groq", "ok": 1, "tries": 1}]


def test_falls_back_when_first_provider_fails():
    send = FakeSend({"groq": [RuntimeError("429 rate limit")], "gemini": [GOOD]})
    data, used = call_llm("t", "sys", "q", need_ok, providers=[A, B], send=send)
    assert used == "gemini"
    assert usage_rows() == [{"provider": "groq", "ok": 0, "tries": 1}, {"provider": "gemini", "ok": 1, "tries": 1}]


def test_self_fix_sends_the_error_back():
    send = FakeSend({"groq": ["sorry, here it is: not json", '```json\n{"ok": false}\n```', GOOD]})
    data, used = call_llm("t", "sys", "q", need_ok, providers=[A], send=send)
    assert data == {"ok": True}
    # 2nd try was told what was wrong with the 1st reply
    assert "no JSON object found" in send.calls[1][1][-1]
    # 3rd try was told the validator's message
    assert "'ok' must be true" in send.calls[2][1][-1]
    assert usage_rows() == [{"provider": "groq", "ok": 1, "tries": 3}]


def test_gives_up_after_3_bad_replies_then_uses_next_provider():
    send = FakeSend({"groq": ["bad", "bad", "bad"], "gemini": [GOOD]})
    _, used = call_llm("t", "sys", "q", need_ok, providers=[A, B], send=send)
    assert used == "gemini"
    assert usage_rows()[0] == {"provider": "groq", "ok": 0, "tries": 3}


def test_all_providers_fail():
    send = FakeSend({"groq": [RuntimeError("down")], "gemini": [RuntimeError("down")]})
    with pytest.raises(LLMError, match="All providers failed"):
        call_llm("t", "sys", "q", need_ok, providers=[A, B], send=send)


def test_cache_skips_the_second_call():
    send = FakeSend({"groq": [GOOD]})
    call_llm("t", "sys", "q", need_ok, providers=[A], send=send)
    data, used = call_llm("t", "sys", "q", need_ok, providers=[A], send=send)
    assert used == "cache" and data == {"ok": True}
    assert len(send.calls) == 1


def test_changed_prompt_is_not_served_from_cache():
    send = FakeSend({"groq": [GOOD, GOOD]})
    call_llm("t", "sys v1", "q", need_ok, providers=[A], send=send)
    _, used = call_llm("t", "sys v2", "q", need_ok, providers=[A], send=send)
    assert used == "groq"


def test_no_keys_means_no_provider():
    with pytest.raises(NoProviderError):
        call_llm("t", "sys", "q", need_ok)  # conftest removes all API keys
