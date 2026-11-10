"""Run student code safely in Judge0 (a sandbox). We NEVER run student code on our own server.

Setup: add JUDGE0_KEY to .env (free key from RapidAPI, see README).
Self-hosted Judge0? Set JUDGE0_URL to your server and leave JUDGE0_KEY empty.

Tests pass in a fake `send` function, so no real Judge0 is called.
"""
import base64
import json
import os
import urllib.error
import urllib.request
from typing import Callable

# Judge0 CE language ids. Java code must use `public class Main`.
LANGUAGES = {
    "python": 71,       # Python 3
    "cpp": 54,          # C++ (GCC)
    "java": 62,         # Java (OpenJDK)
    "javascript": 63,   # JavaScript (Node.js)
}

RAPIDAPI_URL = "https://judge0-ce.p.rapidapi.com"

# Judge0 status id -> short, friendly message for students.
FRIENDLY = {
    3: "Ran successfully",
    4: "Ran successfully",          # "Wrong Answer": we don't send expected output, so treat as ran
    5: "Too slow: time limit crossed",
    6: "Compile error",
    7: "Runtime error (crash)", 8: "Runtime error (crash)", 9: "Runtime error (crash)",
    10: "Runtime error (crash)", 11: "Runtime error (crash)", 12: "Runtime error (crash)",
}


class RunnerError(Exception):
    """Judge0 failed. The message is safe to show the student."""


class NotConfigured(RunnerError):
    """No Judge0 key/URL in .env."""


def _settings() -> tuple[str, str, str]:
    """(url, key, host). Read every time so a .env change + restart is enough."""
    key = os.getenv("JUDGE0_KEY", "").strip()
    url = os.getenv("JUDGE0_URL", "").strip().rstrip("/")
    if not url and key:
        url = RAPIDAPI_URL
    host = os.getenv("JUDGE0_HOST", "").strip() or url.split("://")[-1].split("/")[0]
    return url, key, host


def is_configured() -> bool:
    return bool(_settings()[0])


def judge0_send(payload: dict) -> dict:
    """POST one submission to Judge0 and wait for the result."""
    url, key, host = _settings()
    if not url:
        raise NotConfigured("The code runner is not set up yet. Add JUDGE0_KEY in .env.")
    headers = {"Content-Type": "application/json", "User-Agent": "dsa-guide"}
    if key:
        headers["X-RapidAPI-Key"] = key
        headers["X-RapidAPI-Host"] = host
    req = urllib.request.Request(
        f"{url}/submissions?base64_encoded=true&wait=true&fields=stdout,stderr,compile_output,status,time,memory",
        data=json.dumps(payload).encode(), headers=headers, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode())
    except urllib.error.HTTPError as err:
        if err.code in (401, 403):
            raise RunnerError("Code runner key is wrong. Check JUDGE0_KEY in .env.")
        if err.code == 429:
            raise RunnerError("Today's free code runs are used up. Try again tomorrow.")
        raise RunnerError(f"Code runner error ({err.code}). Try again.")
    except (urllib.error.URLError, TimeoutError):
        raise RunnerError("Couldn't reach the code runner. Check your internet and try again.")


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _unb64(text: str | None) -> str:
    return base64.b64decode(text).decode(errors="replace") if text else ""


def run_code(language: str, code: str, stdin: str = "", send: Callable[[dict], dict] | None = None,
             cpu_time_limit: int = 2) -> dict:
    """Run code in the sandbox and return a student-friendly result."""
    send = send or judge0_send
    if language not in LANGUAGES:
        raise ValueError(f"unknown language '{language}'")
    payload = {
        "language_id": LANGUAGES[language],
        "source_code": _b64(code),
        "stdin": _b64(stdin),
        "cpu_time_limit": cpu_time_limit,
        "wall_time_limit": cpu_time_limit * 3,
        "memory_limit": 128000,   # KB
    }
    result = send(payload)
    status = result.get("status") or {}
    status_id = status.get("id", 0)
    return {
        "ok": status_id in (3, 4),
        "status": FRIENDLY.get(status_id, status.get("description") or "Unknown result"),
        "stdout": _unb64(result.get("stdout")),
        "stderr": _unb64(result.get("stderr")),
        "compile_output": _unb64(result.get("compile_output")),
        "time": result.get("time"),
        "memory": result.get("memory"),
    }
