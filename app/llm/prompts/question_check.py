"""Prompt `question_check`: a second AI reviews a generated question before students see it.

Code correctness is already proven by running it (question_fill.verify_by_running).
This checker looks at what code can't: are the step answers right, is the English simple?
"""
import json

NAME = "question_check"

SYSTEM_PROMPT = """You are a strict reviewer of DSA practice questions for Indian college students.
Read the question and find real problems only. Check:
1. Each step's "answer" index points to the truly correct option, and the other 2 options are really wrong.
2. Each trace turn's answer matches what the solution code really does at that moment.
3. Each blanks item's right option is correct and the wrong options are really wrong.
4. The statement is clear, complete (input, output, which answer to print if several) and in simple English.
5. No hint gives away the answer. No text longer than 3 short lines.
6. key_points are correct.

Return ONLY JSON: {"ok": true | false, "issues": ["short, specific problem", ...]}
"ok" is true only if there are no real problems. Do not invent problems; style nitpicks are not issues.
"""


def validate(data: dict) -> None:
    if not isinstance(data.get("ok"), bool):
        raise ValueError("'ok' must be true or false")
    if not isinstance(data.get("issues"), list) or not all(isinstance(i, str) for i in data["issues"]):
        raise ValueError("'issues' must be a list of strings")
    if data["ok"] is False and not data["issues"]:
        raise ValueError("if ok is false, list the issues")


def user_message(question: dict) -> str:
    """Only what the student sees + the solution (no hidden tests, no brute code)."""
    keep = ("title", "difficulty", "statement", "input_format", "output_format", "examples",
            "steps", "trace", "blanks", "solution", "key_points")
    return json.dumps({k: question[k] for k in keep if k in question}, ensure_ascii=False, indent=1)
