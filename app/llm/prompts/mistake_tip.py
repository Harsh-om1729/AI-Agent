"""Prompt `mistake_tip` (mistake_tip.txt): one warm tip for the Home (Today) page.

Runs ONLY when code finds the same missed key point 3 or more times for one student
(method.maybe_make_tip). The tip is saved, so it is made once, not on every page load.
"""
from app.llm import prompts

NAME = "mistake_tip"
TEMPERATURE = 0.5


def prompt(point: str, count: int, titles: list[str], pattern: str) -> str:
    return prompts.build(NAME, missed_point=point, count=count, question_titles=", ".join(titles), pattern=pattern)


def validate(data: dict) -> None:
    tip = data.get("tip")
    if not isinstance(tip, str) or not tip.strip():
        raise ValueError("'tip' must be a non-empty string")
    if len(tip) > 260 or len([ln for ln in tip.splitlines() if ln.strip()]) > 2:
        raise ValueError("'tip' must be 2 short lines")
    hint = data.get("practice_question_hint")
    if not isinstance(hint, str) or not hint.strip() or len(hint) > 160:
        raise ValueError("'practice_question_hint' must be one short line")
