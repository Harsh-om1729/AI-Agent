"""Prompt `problem_check` (problem_check.txt): strict checker for a key_points_fill card. Temperature 0.2.
Always run on a DIFFERENT provider from the writer (call_llm avoid=...), never cached."""
import json

from app.llm import prompts

NAME = "problem_check"
TEMPERATURE = 0.2


def prompt(p: dict) -> str:
    card = {k: p[k] for k in ("summary", "key_points", "recall") if k in p}
    return prompts.build(NAME, title=p["title"], difficulty=p["difficulty"], pattern=p["pattern"],
                         card=json.dumps(card, ensure_ascii=False, indent=1))


def validate(d: dict) -> None:
    if not isinstance(d.get("ok"), bool):
        raise ValueError("'ok' must be true or false")
    fixes = d.get("fixes")
    if not isinstance(fixes, list) or not all(isinstance(f, str) for f in fixes):
        raise ValueError("'fixes' must be a list of strings")
    if not d["ok"] and not fixes:
        raise ValueError("ok is false, so list at least one fix")
