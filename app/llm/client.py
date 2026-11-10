"""call_llm(): the ONE function every feature uses to talk to an AI model.

What it does, in order:
  1. Cache   - same prompt + same input asked before? Return the saved answer (free, instant).
  2. Fallback - try Groq, then Gemini, then OpenRouter (only those with a key in .env).
  3. Self-fix - if the reply is not valid JSON, send the error back and ask again (max 3 tries).
  4. Log     - every provider try is written to the llm_usage table (to watch free limits).

Tests pass in fake `providers` and a fake `send` function, so no real API is called.
"""
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from typing import Callable

from app import config
from app.db import get_db, now


class LLMError(Exception):
    """Every provider failed."""


class NoProviderError(LLMError):
    """No API key is set, so there is nobody to ask."""


@dataclass
class Provider:
    name: str
    base_url: str
    api_key: str
    model: str


def default_providers() -> list[Provider]:
    """Providers that have a key in .env, in fallback order."""
    found = []
    for name, base_url, key_env, model_env, model_default in config.PROVIDER_SETTINGS:
        key = os.getenv(key_env)
        if key:
            found.append(Provider(name, base_url, key, os.getenv(model_env, model_default)))
    return found


def openai_send(provider: Provider, messages: list[dict]) -> str:
    """Send messages to a real provider and return the reply text."""
    try:
        from openai import OpenAI  # imported here so tests don't need the package configured
    except ImportError:
        raise RuntimeError("the 'openai' package is missing. Start the app with: python3 run.py")

    client = OpenAI(base_url=provider.base_url, api_key=provider.api_key, timeout=60)
    reply = client.chat.completions.create(model=provider.model, messages=messages, temperature=0.4)
    return reply.choices[0].message.content or ""


def extract_json(text: str) -> dict:
    """Models sometimes wrap JSON in ```json ... ``` - pull out the {...} part."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("no JSON object found in the reply")
    data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("the JSON must be an object")
    return data


def _cache_key(prompt_name: str, system: str, user: str) -> str:
    # The system prompt is part of the key, so editing a prompt gives fresh answers.
    return hashlib.sha256(f"{prompt_name}\n{system}\n{user}".encode()).hexdigest()


def _log_usage(prompt_name, provider, ok, tries, ms, error=None):
    with get_db() as db:
        db.execute(
            "INSERT INTO llm_usage (prompt, provider, model, ok, tries, ms, error, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (prompt_name, provider.name, provider.model, int(ok), tries, ms, (error or "")[:500] or None, now()),
        )


def _ask_one(provider, system, user, validate, send, max_tries, counter) -> dict:
    """Ask one provider, with the self-fix loop. counter[0] counts the tries."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    last_error = None
    for _ in range(max_tries):
        counter[0] += 1
        text = send(provider, messages)
        try:
            data = extract_json(text)
            validate(data)
            return data
        except (ValueError, json.JSONDecodeError) as err:
            last_error = err
            messages.append({"role": "assistant", "content": text})
            messages.append({"role": "user", "content": f"Your JSON had a problem: {err}. Return the full corrected JSON only."})
    raise ValueError(f"no valid JSON after {max_tries} tries: {last_error}")


def call_llm(
    prompt_name: str,
    system: str,
    user: str,
    validate: Callable[[dict], None],
    *,
    providers: list[Provider] | None = None,
    send: Callable[[Provider, list[dict]], str] = openai_send,
    use_cache: bool = True,
    max_tries: int = 3,
) -> tuple[dict, str]:
    """Return (validated JSON, provider name). Provider name is "cache" for cached answers.

    validate(data) must raise ValueError with a clear message when data is not usable.
    Never put passwords or personal data in `user`.
    """
    key = _cache_key(prompt_name, system, user)
    if use_cache:
        with get_db() as db:
            row = db.execute("SELECT response_json FROM llm_cache WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row["response_json"]), "cache"

    providers = default_providers() if providers is None else providers
    if not providers:
        raise NoProviderError("no API key set in .env")

    errors = []
    for provider in providers:
        counter, start = [0], time.monotonic()
        try:
            data = _ask_one(provider, system, user, validate, send, max_tries, counter)
        except Exception as err:  # rate limit, network, bad JSON... -> try the next provider
            _log_usage(prompt_name, provider, False, counter[0], int((time.monotonic() - start) * 1000), str(err))
            errors.append(f"{provider.name}: {err}")
            continue
        _log_usage(prompt_name, provider, True, counter[0], int((time.monotonic() - start) * 1000))
        if use_cache:
            with get_db() as db:
                db.execute(
                    "INSERT OR REPLACE INTO llm_cache (key, prompt, response_json, provider, created_at) VALUES (?, ?, ?, ?, ?)",
                    (key, prompt_name, json.dumps(data), provider.name, now()),
                )
        return data, provider.name
    raise LLMError("All providers failed: " + " | ".join(errors))
