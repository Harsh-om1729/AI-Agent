"""Prompt `key_points_fill` (key_points_fill.txt): our revision card for a problem in the list.

Input: title, topic, pattern, difficulty (the owner writes these by hand in data/problems/<id>.json).
Output: summary, key points, time, recall options. Then `problem_check` (another provider) must pass it.
Run by scripts/fill_problems.py. Never sees or copies the original problem statement.
"""
from app.llm import prompts

NAME = "key_points_fill"
TEMPERATURE = 0.4


def prompt(p: dict) -> str:
    return prompts.build(NAME, title=p["title"], topic=p["topic"], pattern=p["pattern"], difficulty=p["difficulty"])


def make_validator(pattern: str):
    def validate(d: dict) -> None:
        if not isinstance(d.get("summary"), str) or not d["summary"].strip() or len(d["summary"]) > 240:
            raise ValueError("'summary' must be 1-2 short lines")
        pts = d.get("key_points")
        if not isinstance(pts, list) or not 3 <= len(pts) <= 5 or not all(isinstance(x, str) and x.strip() for x in pts):
            raise ValueError("'key_points' must be 3 to 5 strings")
        if any(len(x.split()) > 16 for x in pts):
            raise ValueError("each key point must be under 12 words")
        po, co = d.get("pattern_options"), d.get("complexity_options")
        for name, opts in (("pattern_options", po), ("complexity_options", co)):
            if not isinstance(opts, list) or len(opts) != 3 or len({str(o).strip().lower() for o in opts}) != 3:
                raise ValueError(f"'{name}' must be 3 different strings")
        if po[0].strip().lower() != pattern.strip().lower():
            raise ValueError(f"pattern_options[0] must be exactly '{pattern}'")
        if d.get("time") not in co:
            raise ValueError("'time' must be one of complexity_options")
    return validate
