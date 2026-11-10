"""Prompt `question_fill`: one syllabus idea -> a full question (statement, tests, steps, solution).

Used only by scripts/pregenerate.py (offline, once). Students never wait for this.
`validate()` checks the shape AND runs the solution against a simple brute-force solution,
so every test output is proven before a student sees it.
"""
import textwrap

from app.llm.prompts import dsa_steps
from app.services import verify

NAME = "question_fill"

SYSTEM_PROMPT = """You write DSA practice questions for Indian college students preparing for placements.
Write everything in YOUR OWN words (never copy LeetCode or any site).
Use very simple words. Max 2-3 short lines per explanation. Give an example first.

You get: topic, pattern, family, title, difficulty and a one-line idea.
Return ONLY valid JSON (no markdown) in exactly this shape:
{
  "statement": "2-3 short sentences: what to compute",
  "input_format": "1 short line, e.g. Line 1: n. Line 2: n numbers.",
  "output_format": "1 short line, e.g. One number.",
  "constraints": "short, e.g. 1 <= n <= 10^5, -10^9 <= a[i] <= 10^9",
  "examples": [
    {"input": "stdin text", "output": "exact stdout", "why": "1 short line using the example numbers"}
  ],
  "test_inputs": ["stdin text", "..."],
  "steps": [5 guided steps, see below],
  "trace": {"intro": "...", "turns": [3-4 turns, see below]},
  "blanks": {"items": [2-3 items, see below]},
  "solution": {"code": "Python 3", "time": "O(...)", "space": "O(...)", "dry_run": "2-3 lines on example 1"},
  "brute_code": "Python 3: the simplest slow but surely-correct solution",
  "key_points": ["3-5 short points: pattern, data structure, the trick, complexity, edge case"]
}

Input / output rules (very important, our judge compares stdout):
- Programs read ALL input from stdin and print to stdout. No prompts, no extra text.
- A list of numbers is given as: line 1 = n, line 2 = n numbers separated by spaces (empty line if n = 0).
- A string is given on its own line. Extra values (target, k ...) each go on their own line after the list.
- Print lists as numbers separated by single spaces on ONE line. Print booleans as true / false.
- The answer must be UNIQUE for every input. If many answers are possible, the statement must say
  exactly which one to print (e.g. "print the smaller index first", "print groups sorted").
- Linked lists: input is the list values like an array; the code builds the list itself (define a Node class).

Tests:
- "examples": exactly 2, small, shown to the student.
- "test_inputs": 8-10 hidden tests: edge cases (smallest n, duplicates, negatives, no answer) and
  1-2 bigger ones (n up to 1000). Keep them small enough for brute_code to finish in 2 seconds.
- Only give test INPUTS. We compute the outputs by running your code.

"steps": exactly 5 objects {"label","question","options"(3),"answer"(0-2),"hint","wrong","explain"}
  with labels in order: "Understand the question", "Think of the simplest idea", "Check the cost",
  "Find the key insight", "Pick the right tool". Put the right answer in different positions.
"trace": runs solution.code on example 1. Each turn {"state","question","options"(3),"answer","hint","explain"};
  "state" shows the variables just before that move.
"blanks": each item {"options"(3),"answer","hint"}. The right option is copied EXACTLY from solution.code
  (5+ characters, appears only once there, in code order). Wrong options are common mistakes.
"solution.code": clean, short, commented Python 3 using only the standard library.
"""

MAX_TEXT = 260   # characters: about 3 short lines on a phone


def _student_view(data: dict, meta: dict) -> dict:
    """The shape dsa_steps.validate() understands, so we reuse its checks."""
    ex = data["examples"][0]
    return {
        "title": meta["title"], "difficulty": meta["difficulty"], "statement": data["statement"],
        "example": f"{ex['input']} -> {ex['output']}", "steps": data["steps"], "trace": data.get("trace"),
        "blanks": data.get("blanks"), "solution": data["solution"],
    }


def check_shape(data: dict, meta: dict) -> None:
    for key in ("statement", "input_format", "output_format", "examples", "test_inputs", "steps", "solution", "brute_code", "key_points"):
        if key not in data:
            raise ValueError(f"missing key '{key}'")
    if not isinstance(data["examples"], list) or len(data["examples"]) != 2:
        raise ValueError("'examples' must have exactly 2 items")
    for n, ex in enumerate(data["examples"], 1):
        if not isinstance(ex, dict) or not all(isinstance(ex.get(k), str) for k in ("input", "output", "why")):
            raise ValueError(f"example {n} needs string 'input', 'output' and 'why'")
    tests = data["test_inputs"]
    if not isinstance(tests, list) or not 6 <= len(tests) <= 12 or not all(isinstance(t, str) for t in tests):
        raise ValueError("'test_inputs' must be a list of 6-12 strings")
    if not isinstance(data["key_points"], list) or not 3 <= len(data["key_points"]) <= 6:
        raise ValueError("'key_points' must have 3-5 short strings")
    if len(data["statement"]) > 2 * MAX_TEXT:
        raise ValueError("'statement' is too long: max 2-3 short sentences")
    for n, s in enumerate(data["steps"], 1):
        for key in ("question", "hint", "wrong", "explain"):
            if len(str(s.get(key, ""))) > MAX_TEXT:
                raise ValueError(f"step {n} '{key}' is too long: max 2-3 short lines")
    dsa_steps.validate(_student_view(data, meta))   # steps, trace, blanks (also cuts blanks.code)


def verify_by_running(data: dict) -> list[dict]:
    """Run solution.code and brute_code on every input. Returns the hidden tests with outputs.

    Raises ValueError with a message the AI can act on (it goes back through the self-fix loop).
    """
    # Models sometimes indent the whole program; Python refuses that, so remove the shared indent.
    data["solution"]["code"] = textwrap.dedent(data["solution"]["code"]).strip("\n") + "\n"
    data["brute_code"] = textwrap.dedent(data["brute_code"]).strip("\n") + "\n"
    fast, slow = data["solution"]["code"], data["brute_code"]
    for n, ex in enumerate(data["examples"], 1):
        got = verify.run_python(fast, ex["input"])
        if not got.ok:
            raise ValueError(f"solution.code fails on example {n}: {got.error}")
        if verify.same(got.out, ex["output"]) is False:
            raise ValueError(f"example {n}: solution.code printed {got.out.strip()!r} but the example output says {ex['output'].strip()!r}")
        brute = verify.run_python(slow, ex["input"])
        if not brute.ok or not verify.same(brute.out, ex["output"]):
            raise ValueError(f"example {n}: brute_code printed {brute.out.strip()!r} ({brute.error or 'ok'}) but the example output says {ex['output'].strip()!r}")
    tests = []
    for n, inp in enumerate(data["test_inputs"], 1):
        got = verify.run_python(fast, inp)
        if not got.ok:
            raise ValueError(f"solution.code fails on test_inputs[{n - 1}]: {got.error}")
        brute = verify.run_python(slow, inp)
        if not brute.ok:
            raise ValueError(f"brute_code fails on test_inputs[{n - 1}]: {brute.error}. Make that input smaller or fix brute_code.")
        if not verify.same(got.out, brute.out):
            raise ValueError(f"test_inputs[{n - 1}]: solution.code printed {got.out.strip()[:80]!r} but brute_code printed {brute.out.strip()[:80]!r}. One is wrong, or the answer is not unique.")
        if not got.out.strip() and "empty" not in data["output_format"].lower():
            raise ValueError(f"test_inputs[{n - 1}]: nothing was printed")
        tests.append({"input": inp, "output": got.out.strip()})
    return tests


def make_validator(meta: dict):
    """validate(data) for call_llm: shape checks, then prove the answers by running code."""
    def validate(data: dict) -> None:
        check_shape(data, meta)
        data["tests"] = verify_by_running(data)
    return validate


def user_message(meta: dict, fix_notes: list[str] | None = None) -> str:
    msg = (f"Topic: {meta['topic']}\nPattern: {meta['pattern']}\nFamily: {meta['family']}\n"
           f"Title: {meta['title']}\nDifficulty: {meta['difficulty']}\nIdea: {meta['idea']}")
    if fix_notes:
        msg += "\n\nA reviewer found these problems in your last version. Fix them:\n- " + "\n- ".join(fix_notes)
    return msg
