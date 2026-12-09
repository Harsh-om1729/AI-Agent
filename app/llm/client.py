"""call_llm(): the ONE function every feature uses to talk to an AI model.

What it does, in order:
  1. Cache   - same prompt + same input asked before? Return the saved answer (free, instant).
  2. Fallback - try Groq, then Gemini, then OpenRouter (only those with a key in .env).
  3. Self-fix - if the reply is not valid JSON, send the error back and ask again (max 3 tries).
  4. Log     - every provider try is written to the llm_usage table (to watch free limits).

<<<<<<< HEAD
run_agent(): the same, but the model may call our TOOLS (search the bank, run tests...) in a loop
before it gives its final JSON. Used by the content builder and the tutor.

Tests pass in fake `providers` and a fake `send` / `chat` function, so no real API is called.
"""
import hashlib
import inspect
=======
Tests pass in fake `providers` and a fake `send` function, so no real API is called.
"""
import hashlib
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
import json
import os
import re
import time
<<<<<<< HEAD
from dataclasses import dataclass, field
=======
from dataclasses import dataclass
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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


<<<<<<< HEAD
def _client(provider: Provider):
=======
def openai_send(provider: Provider, messages: list[dict]) -> str:
    """Send messages to a real provider and return the reply text."""
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    try:
        from openai import OpenAI  # imported here so tests don't need the package configured
    except ImportError:
        raise RuntimeError("the 'openai' package is missing. Start the app with: python3 run.py")
<<<<<<< HEAD
    return OpenAI(base_url=provider.base_url, api_key=provider.api_key, timeout=60)


MINUTE_WAIT_MAX = 25     # seconds: a per-minute limit that clears this fast is worth waiting for


def _minute_retry(call):
    """Free tiers say "Please try again in 3.4s" on per-minute limits: wait and try once more.
    Daily limits (or long waits) are raised at once, so the next provider is tried."""
    try:
        return call()
    except Exception as err:
        text = str(getattr(err, "body", "") or err)
        m = re.search(r"try again in ([0-9.]+)s", text)
        if "429" not in str(err) or not m or float(m.group(1)) > MINUTE_WAIT_MAX or re.search(r"per day|PerDay|TPD|RPD", text):
            raise
        time.sleep(float(m.group(1)) + 1)
        return call()


def openai_send(provider: Provider, messages: list[dict], temperature: float = 0.5, json_mode: bool = True) -> str:
    """Send messages to a real provider and return the reply text.

    json_mode asks the provider for a JSON object. A provider that doesn't support it gets the plain request.
    """
    client = _client(provider)
    args = {"model": provider.model, "messages": messages, "temperature": temperature}
    if json_mode:
        try:
            reply = _minute_retry(lambda: client.chat.completions.create(**args, response_format={"type": "json_object"}))
            return reply.choices[0].message.content or ""
        except Exception as err:          # e.g. "response_format is not supported" -> ask again without it
            if "response_format" not in str(err) and "json" not in str(err).lower():
                raise
    reply = _minute_retry(lambda: client.chat.completions.create(**args))
    return reply.choices[0].message.content or ""


def _send(send: Callable, provider: Provider, messages: list[dict], **opts) -> str:
    """Call `send`, passing only the options it accepts (test fakes take just provider + messages)."""
    params = inspect.signature(send).parameters
    if not any(p.kind == p.VAR_KEYWORD for p in params.values()):
        opts = {k: v for k, v in opts.items() if k in params}
    return send(provider, messages, **opts)


=======

    client = OpenAI(base_url=provider.base_url, api_key=provider.api_key, timeout=60)
    reply = client.chat.completions.create(model=provider.model, messages=messages, temperature=0.4)
    return reply.choices[0].message.content or ""


>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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


<<<<<<< HEAD
def _ask_one(provider, system, user, validate, send, max_tries, counter, opts) -> dict:
=======
def _ask_one(provider, system, user, validate, send, max_tries, counter) -> dict:
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    """Ask one provider, with the self-fix loop. counter[0] counts the tries."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    last_error = None
    for _ in range(max_tries):
        counter[0] += 1
<<<<<<< HEAD
        text = _send(send, provider, messages, **opts)
=======
        text = send(provider, messages)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD
    temperature: float = 0.5,
    json_mode: bool = True,
    avoid: str | None = None,
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
) -> tuple[dict, str]:
    """Return (validated JSON, provider name). Provider name is "cache" for cached answers.

    validate(data) must raise ValueError with a clear message when data is not usable.
<<<<<<< HEAD
    avoid = a provider name NOT to use when another one is available (the checker must not
    review its own work). Never put passwords or personal data in `user`.
=======
    Never put passwords or personal data in `user`.
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    """
    key = _cache_key(prompt_name, system, user)
    if use_cache:
        with get_db() as db:
            row = db.execute("SELECT response_json FROM llm_cache WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row["response_json"]), "cache"

<<<<<<< HEAD
    providers = _order(default_providers() if providers is None else providers, avoid)
=======
    providers = default_providers() if providers is None else providers
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    if not providers:
        raise NoProviderError("no API key set in .env")

    errors = []
<<<<<<< HEAD
    opts = {"temperature": temperature, "json_mode": json_mode}
    for provider in providers:
        counter, start = [0], time.monotonic()
        try:
            data = _ask_one(provider, system, user, validate, send, max_tries, counter, opts)
=======
    for provider in providers:
        counter, start = [0], time.monotonic()
        try:
            data = _ask_one(provider, system, user, validate, send, max_tries, counter)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        except Exception as err:  # rate limit, network, bad JSON... -> try the next provider
            _log_usage(prompt_name, provider, False, counter[0], int((time.monotonic() - start) * 1000), str(err))
            errors.append(f"{provider.name}: {err}")
            continue
        _log_usage(prompt_name, provider, True, counter[0], int((time.monotonic() - start) * 1000))
        if use_cache:
            with get_db() as db:
                db.execute(
<<<<<<< HEAD
                    "INSERT INTO llm_cache (key, prompt, response_json, provider, created_at) VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT(key) DO UPDATE SET prompt = excluded.prompt, response_json = excluded.response_json,"
                    " provider = excluded.provider, created_at = excluded.created_at",
=======
                    "INSERT OR REPLACE INTO llm_cache (key, prompt, response_json, provider, created_at) VALUES (?, ?, ?, ?, ?)",
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
                    (key, prompt_name, json.dumps(data), provider.name, now()),
                )
        return data, provider.name
    raise LLMError("All providers failed: " + " | ".join(errors))
<<<<<<< HEAD


def checker_providers(writer: str) -> list[Provider]:
    """Every provider except the writer, then (last resort) a DIFFERENT model on the writer's provider."""
    others = [p for p in default_providers() if p.name != writer]
    name, key_env, model = config.CHECK_FALLBACK
    for p in default_providers():
        if p.name == name and p.model != model and os.getenv(key_env):
            others.append(Provider(f"{name}:{model}", p.base_url, os.getenv(key_env), model))
    return others


def _order(providers: list[Provider], avoid: str | None) -> list[Provider]:
    """Drop the provider to avoid, unless it is the only one we have."""
    if not avoid:
        return list(providers)
    others = [p for p in providers if p.name != avoid]
    return others or list(providers)


# ---------- agents: the model may call our tools before answering ----------

@dataclass
class Tool:
    name: str
    description: str
    parameters: dict                      # JSON schema of the arguments
    fn: Callable[..., object]             # our Python code; the result goes back to the model as JSON

    def spec(self) -> dict:
        """What the provider sees. No "required" list: some providers (Groq) reject a call with a missing field
        before we see it. Our own code checks the arguments and explains what is missing instead."""
        params = {k: v for k, v in self.parameters.items() if k != "required"}
        return {"type": "function", "function": {"name": self.name, "description": self.description, "parameters": params}}


@dataclass
class AgentResult:
    data: dict
    provider: str
    steps: int
    tool_calls: list[str] = field(default_factory=list)


def openai_chat(provider: Provider, messages: list[dict], tools: list[dict], temperature: float = 0.5) -> dict:
    """One model turn with tools. Returns {"content": str, "tool_calls": [{"id", "name", "arguments"}]}."""
    client = _client(provider)
    reply = _minute_retry(lambda: client.chat.completions.create(model=provider.model, messages=messages, tools=tools,
                                                                 tool_choice="auto", temperature=temperature))
    msg = reply.choices[0].message
    calls = [{"id": c.id, "name": c.function.name, "arguments": c.function.arguments or "{}"} for c in (msg.tool_calls or [])]
    # Send the model's OWN message back next turn: some providers (Gemini) attach hidden data to tool calls
    # (e.g. a "thought signature") and refuse the next turn (400) if it is missing.
    return {"content": msg.content or "", "tool_calls": calls, "raw": msg.model_dump(exclude_none=True)}


MAX_TOOL_RESULT = 6000   # characters of one tool result sent back to the model
AGENT_MAX_CHARS = 18_000  # ~4,500 tokens: free tiers refuse big requests (Groq: 8,000 tokens a minute incl. the reply)
KEEP_RECENT = 3           # the last few messages always stay in full


def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n] + " …(shortened: you already read this)"


def compact(messages: list[dict], limit: int = AGENT_MAX_CHARS) -> list[dict]:
    """A copy of the conversation that fits the free tier: older tool results and old tool-call
    arguments (big code strings) are shortened. The system prompt, the task and the latest messages stay whole."""
    size = lambda ms: sum(len(json.dumps(m, ensure_ascii=False)) for m in ms)   # noqa: E731
    if size(messages) <= limit:
        return messages
    out = [dict(m) for m in messages]
    for m in out[2:-KEEP_RECENT]:
        if m.get("role") == "tool":
            m["content"] = _short(m["content"], 300)
        elif m.get("role") == "assistant" and m.get("tool_calls"):
            m["tool_calls"] = [{**c, "function": {**c["function"], "arguments": _short(c["function"].get("arguments", ""), 200)}}
                               for c in m["tool_calls"]]
            m["content"] = _short(m.get("content") or "", 300)
        elif m.get("role") in ("assistant", "user"):
            m["content"] = _short(m.get("content") or "", 600)
    return out


_BAD_TOOL_CALL = re.compile(r"parse tool call|tool call validation|did not match schema|tool_use_failed|"
                            r"invalid.{0,20}function.{0,20}arguments", re.IGNORECASE)


def _run_tool(tools: dict[str, Tool], call: dict) -> str:
    tool = tools.get(call["name"])
    if not tool:
        return json.dumps({"error": f"unknown tool {call['name']!r}. Tools: {', '.join(tools)}"})
    try:
        args = json.loads(call["arguments"] or "{}")
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
        props = tool.parameters.get("properties", {})
        for alias, real in (("query", "text"), ("text", "query"), ("program", "code"), ("source", "code")):
            if real in props and real not in args and alias in args and alias not in props:
                args[real] = args.pop(alias)                      # a common other name for the same field
        missing = [k for k in tool.parameters.get("required", []) if k not in args]
        if missing:
            raise ValueError(f"{tool.name} needs: {', '.join(missing)}. Call it again with those fields.")
        args = {k: v for k, v in args.items() if k in props} if props else args
        result = tool.fn(**args)
    except TypeError as err:
        result = {"error": f"bad arguments for {tool.name}: {err}"}
    except (ValueError, json.JSONDecodeError) as err:
        result = {"error": str(err)}
    return json.dumps(result, ensure_ascii=False)[:MAX_TOOL_RESULT]


def _agent_one(provider, system, user, tools, validate, chat, max_steps, temperature, counter, used) -> dict:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    specs = [t.spec() for t in tools.values()]
    bad_calls, last_problem = 0, ""
    for _ in range(max_steps):
        counter[0] += 1
        try:
            msg = chat(provider, compact(messages), specs, temperature)
        except Exception as err:
            # The model wrote a tool call the provider could not read (e.g. Groq: "Failed to parse tool call
            # arguments as JSON"). That is the model's slip, not an outage: tell it and let it try again.
            if not _BAD_TOOL_CALL.search(str(err)) or bad_calls >= 2:
                raise
            bad_calls += 1
            messages.append({"role": "user", "content": "Your last tool call had arguments that were not valid JSON. "
                             "Call the tool again with valid JSON arguments (write newlines inside strings as \\n), "
                             "or return the final JSON."})
            continue
        if msg["tool_calls"]:
            messages.append(msg.get("raw") or {"role": "assistant", "content": msg["content"] or "", "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}} for c in msg["tool_calls"]]})
            for c in msg["tool_calls"]:
                used.append(c["name"])
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": _run_tool(tools, c)})
            continue
        try:
            data = extract_json(msg["content"])
            validate(data)
            return data
        except (ValueError, json.JSONDecodeError) as err:
            last_problem = str(err)
            messages.append({"role": "assistant", "content": msg["content"]})
            messages.append({"role": "user", "content": f"Your JSON had a problem: {err}. Fix it (use the tools if needed) and return the full JSON only."})
    raise ValueError(f"no valid answer within {max_steps} steps" + (f"; last problem: {last_problem[:300]}" if last_problem else
                                                                   " (it kept calling tools)"))


def run_agent(
    prompt_name: str,
    system: str,
    user: str,
    tools: list[Tool],
    validate: Callable[[dict], None],
    *,
    providers: list[Provider] | None = None,
    chat: Callable[..., dict] = openai_chat,
    max_steps: int = 8,
    temperature: float = 0.5,
    avoid: str | None = None,
) -> AgentResult:
    """Let the model use `tools` (at most max_steps model turns), then return its validated JSON.

    Same fallback order and usage log as call_llm. No cache: tool results can change.
    """
    providers = _order(default_providers() if providers is None else providers, avoid)
    if not providers:
        raise NoProviderError("no API key set in .env")
    by_name = {t.name: t for t in tools}
    errors = []
    for provider in providers:
        counter, used, start = [0], [], time.monotonic()
        try:
            data = _agent_one(provider, system, user, by_name, validate, chat, max_steps, temperature, counter, used)
        except Exception as err:
            _log_usage(prompt_name, provider, False, counter[0], int((time.monotonic() - start) * 1000), str(err))
            errors.append(f"{provider.name}: {err}")
            continue
        _log_usage(prompt_name, provider, True, counter[0], int((time.monotonic() - start) * 1000))
        return AgentResult(data, provider.name, counter[0], used)
    raise LLMError("All providers failed: " + " | ".join(errors))


def friendly(err: Exception) -> str:
    """What a STUDENT sees when the AI fails. The full error (with account details) stays in llm_usage only."""
    text = str(err)
    if "429" in text or "rate limit" in text.lower() or "quota" in text.lower():
        return "The free AI is busy right now. Wait one minute and try again. 🙏"
    return "The AI could not answer right now. Try again in a minute."
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
