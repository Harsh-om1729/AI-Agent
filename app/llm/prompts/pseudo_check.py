"""Prompt `pseudo_check` (pseudo_check.txt): Revise mode. The student writes their approach from memory;
the AI marks each of OUR key points hit or missed. Temperature 0.2.

Missed key points go to the student's mistake index (method.save_missed_points), which feeds
the tutor's history and the mistake tips.
"""
from app.llm import prompts

NAME = "pseudo_check"
TEMPERATURE = 0.2
RESULTS = ("remembered", "partly", "forgot")
MIN_TEXT = 10          # shorter than this = "I don't know": graded by code, no AI call


def prompt(q: dict, student_text: str, hints_used: int, time_sec: int) -> str:
    numbered = "\n".join(f"{n}. {p}" for n, p in enumerate(q["key_points"], 1))
    return prompts.build(NAME, statement=q["statement"], key_points_numbered=numbered,
                         student_text=prompts.student(student_text), hints_used=hints_used, time_sec=time_sec)


def make_validator(n_points: int):
    every = set(range(1, n_points + 1))

    def validate(data: dict) -> None:
        if data.get("result") not in RESULTS:
            raise ValueError("'result' must be remembered, partly or forgot")
        for key in ("hit", "missed"):
            v = data.get(key)
            if not isinstance(v, list) or not all(isinstance(x, int) and not isinstance(x, bool) for x in v):
                raise ValueError(f"'{key}' must be a list of key point numbers")
            if not set(v) <= every:
                raise ValueError(f"'{key}' has numbers outside 1-{n_points}")
        hit, missed = set(data["hit"]), set(data["missed"])
        if hit & missed:
            raise ValueError(f"points {sorted(hit & missed)} are in both 'hit' and 'missed'")
        if hit | missed != every:
            raise ValueError(f"every key point 1-{n_points} must be in 'hit' or 'missed' (missing {sorted(every - hit - missed)})")
        if data["result"] == "remembered" and len(missed) > 1:
            raise ValueError("'remembered' allows at most 1 missed point; use 'partly' or 'forgot'")
        if not isinstance(data.get("different_but_correct"), bool):
            raise ValueError("'different_but_correct' must be true or false")
        tip = data.get("tip")
        if not isinstance(tip, str) or not tip.strip() or len(tip) > 220:
            raise ValueError("'tip' must be one short line")
    return validate


def blank_result(n_points: int) -> dict:
    """Empty answer or 'I don't know': all missed, no AI needed."""
    return {"result": "forgot", "hit": [], "missed": list(range(1, n_points + 1)), "different_but_correct": False,
            "tip": "No worries. Read the key points below, then try the steps again."}
