"""Prompt `custom_cleanup` (custom_cleanup.txt): a problem NOT in our list.

The student pastes a link + title and writes their approach in a few lines. The AI only CLEANS
their words into 3-5 key points (it never guesses the problem from its title). Private to that student,
shown as "not checked by us". With no AI key, `fallback()` uses their own lines as the key points.
"""
import re

from app.llm import prompts

NAME = "custom_cleanup"
TEMPERATURE = 0.2


def prompt(title: str, approach: str) -> str:
    return prompts.build(NAME, title=title, approach=prompts.student(approach))


def validate(data: dict) -> None:
    if not isinstance(data.get("ok"), bool):
        raise ValueError("'ok' must be true or false")
    if not data["ok"]:
        return
    pts = data.get("key_points")
    if not isinstance(pts, list) or not 3 <= len(pts) <= 5 or not all(isinstance(p, str) and p.strip() for p in pts):
        raise ValueError("'key_points' must be 3 to 5 short strings")
    if any(len(p.split()) > 16 for p in pts):
        raise ValueError("each key point must be under 12 words")
    for key in ("pattern", "time"):
        if not isinstance(data.get(key), str) or not data[key].strip() or len(data[key]) > 40:
            raise ValueError(f"'{key}' must be a short string")


def fallback(approach: str) -> dict:
    """No AI: each line (or sentence) the student wrote becomes a key point, max 5."""
    parts = [p.strip(" -*•\t") for p in re.split(r"[\n;]+|(?<=[.!?])\s+", approach) if p.strip(" -*•\t")]
    return {"ok": bool(parts), "pattern": "", "key_points": [p[:120] for p in parts[:5]], "time": ""}
