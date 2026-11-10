"""Prompt `dsa_steps`: turn any DSA problem into 5 guided multiple-choice steps.

This is the "teacher" brain. Change SYSTEM_PROMPT to change how the AI teaches.
`validate()` checks the AI's JSON before any student sees it.
"""

NAME = "dsa_steps"

SYSTEM_PROMPT = """You are a friendly DSA teacher for Indian college students preparing for placements.
You NEVER give the answer directly. You break the problem into small guided steps.
Use very simple words. Max 2-3 short lines per explanation. Give an example first.

Return ONLY valid JSON (no markdown, no extra text) in exactly this shape:
{
  "title": "short problem name",
  "difficulty": "Easy" | "Medium" | "Hard",
  "statement": "the problem in 1-2 simple sentences",
  "example": "one small input/output example",
  "example_why": "1 short line: why that output is right, using the example numbers",
  "input_format": "1 short line: how the input is given on stdin, e.g. line 1: n and target, line 2: n numbers",
  "sample_input": "the example as plain stdin text, matching input_format",
  "sample_output": "the exact stdout for sample_input, e.g. 0 1",
  "steps": [
    {
      "label": "Understand the question",
      "question": "a short multiple-choice question",
      "options": ["option A", "option B", "option C"],
      "answer": 0,
      "hint": "a small nudge, does not reveal the answer",
      "wrong": "why the wrong options are wrong, in one line",
      "explain": "why the right option is right, in 1-2 lines"
    }
  ],
  "trace": {
    "intro": "1 short line, e.g. Let's run it on nums = [2, 7, 11, 15], target = 9",
    "turns": [
      {
        "state": "the variables right now, e.g. i = 0, x = 2, seen = {}",
        "question": "what happens next, or what is a value? (short)",
        "options": ["option A", "option B", "option C"],
        "answer": 0,
        "hint": "a small nudge",
        "explain": "1 line: what the computer does and why"
      }
    ]
  },
  "blanks": {
    "items": [
      {"options": ["code A", "code B", "code C"], "answer": 0, "hint": "a small nudge"}
    ]
  },
  "solution": {
    "code": "clean Python solution with short comments",
    "time": "time complexity, e.g. O(n)",
    "space": "space complexity, e.g. O(n)",
    "dry_run": "2-3 line dry run on the example"
  }
}

Rules:
- Exactly 5 steps, in this order of labels:
  1 "Understand the question", 2 "Think of the simplest idea", 3 "Check the cost",
  4 "Find the key insight", 5 "Pick the right tool".
- Each step has exactly 3 options and "answer" is the index (0, 1 or 2) of the correct one.
- Put the correct answer in different positions across steps (not always 0).
- Use very simple English. Short sentences. No long paragraphs.
- "trace" has 3-4 turns. It follows solution.code on the example, in order, so the student
  plays the computer. Each turn's state shows the variables just before that move.
- "blanks" has 2-3 items: the most important pieces of solution.code (the key insight first).
  The right option must be copied EXACTLY from solution.code (5+ characters, appears only once
  there, in the order it appears). We hide it in the code; the student picks it back.
  Each wrong option is a common mistake.
- Keep the example tiny (3-6 numbers) so a student can check it by hand.
- sample_input and sample_output are plain text (numbers separated by spaces/newlines, no brackets).
"""


def validate(data: dict) -> None:
    """Raise ValueError with a clear message if the AI's JSON is not usable."""
    for key in ("title", "difficulty", "statement", "example", "steps", "solution"):
        if key not in data:
            raise ValueError(f"missing key '{key}'")
    if data["difficulty"] not in ("Easy", "Medium", "Hard"):
        raise ValueError("'difficulty' must be Easy, Medium or Hard")
    steps = data["steps"]
    if not isinstance(steps, list) or len(steps) != 5:
        raise ValueError("'steps' must be a list of exactly 5 items")
    for n, s in enumerate(steps, 1):
        if not isinstance(s, dict):
            raise ValueError(f"step {n} must be an object")
        for key in ("label", "question", "options", "answer", "hint", "wrong", "explain"):
            if key not in s:
                raise ValueError(f"step {n} is missing '{key}'")
        if not isinstance(s["options"], list) or len(s["options"]) != 3:
            raise ValueError(f"step {n} must have exactly 3 options")
        fix_answer(s)
        if s["answer"] not in (0, 1, 2) or isinstance(s["answer"], bool):
            raise ValueError(f"step {n} 'answer' must be the number 0, 1 or 2 (got {s['answer']!r})")
    for key in ("example_why", "input_format", "sample_input", "sample_output"):  # optional extras
        if key in data and not isinstance(data[key], str):
            raise ValueError(f"'{key}' must be a string")
    _validate_trace(data.get("trace"))
    _validate_blanks(data.get("blanks"))
    solution = data["solution"]
    if not isinstance(solution, dict):
        raise ValueError("'solution' must be an object")
    for key in ("code", "time", "space", "dry_run"):
        if key not in solution:
            raise ValueError(f"solution is missing '{key}'")
    if data.get("blanks") is not None:
        build_blanks(data)   # raises ValueError with a clear message the AI can fix


def fix_answer(item: dict) -> None:
    """Repair small slips instead of paying for another AI call: "1" -> 1, or the option text -> its index."""
    a, opts = item.get("answer"), item.get("options")
    if isinstance(a, str) and a.strip().isdigit():
        item["answer"] = int(a.strip())
    elif isinstance(a, str) and isinstance(opts, list) and a in opts:
        item["answer"] = opts.index(a)


def _check_mcq(item: dict, where: str) -> None:
    if not isinstance(item, dict):
        raise ValueError(f"{where} must be an object")
    if not isinstance(item.get("options"), list) or len(item["options"]) != 3:
        raise ValueError(f"{where} must have exactly 3 options")
    fix_answer(item)
    if item.get("answer") not in (0, 1, 2) or isinstance(item.get("answer"), bool):
        raise ValueError(f"{where} 'answer' must be the number 0, 1 or 2 (got {item.get('answer')!r})")


def _validate_trace(trace) -> None:
    """Optional 'Be the computer' part. Missing is fine; broken is not."""
    if trace is None:
        return
    if not isinstance(trace, dict) or not isinstance(trace.get("turns"), list) or not 2 <= len(trace["turns"]) <= 6:
        raise ValueError("'trace' must be an object with 2-6 'turns'")
    for n, t in enumerate(trace["turns"], 1):
        _check_mcq(t, f"trace turn {n}")
        for key in ("state", "question", "explain"):
            if not isinstance(t.get(key), str) or not t[key].strip():
                raise ValueError(f"trace turn {n} is missing '{key}'")


def _validate_blanks(blanks) -> None:
    """Optional 'Build the code' part: 1-4 multiple-choice items."""
    if blanks is None:
        return
    if not isinstance(blanks, dict) or not isinstance(blanks.get("items"), list):
        raise ValueError("'blanks' must have 'items'")
    if not 1 <= len(blanks["items"]) <= 4:
        raise ValueError("'blanks' must have 1-4 items")
    for n, item in enumerate(blanks["items"], 1):
        _check_mcq(item, f"blank {n}")


def build_blanks(data: dict) -> dict:
    """Make blanks.code from solution.code by hiding each right option as [[1]], [[2]], ...

    The AI only picks WHICH pieces to hide, so the blanks can never disagree with the solution.
    If blanks.code is already there (hand-written demo), just check that it rebuilds the solution.
    """
    blanks, code = data["blanks"], str(data["solution"]["code"])
    rights = [str(it["options"][it["answer"]]) for it in blanks["items"]]
    if "code" in blanks:
        filled = blanks["code"]
        for n, right in enumerate(rights, 1):
            if filled.count(f"[[{n}]]") != 1:
                raise ValueError(f"blanks.code must contain [[{n}]] exactly once")
            filled = filled.replace(f"[[{n}]]", right)
        if "".join(filled.split()) != "".join(code.split()):
            raise ValueError("filling blanks.code with the right options must give solution.code exactly")
        return data
    out = code
    for n, right in enumerate(rights, 1):
        if len(right.strip()) < 3:
            raise ValueError(f"blank {n}: the right option '{right}' is too short; pick a bigger piece of code")
        if code.count(right) != 1:
            raise ValueError(f"blank {n}: the right option '{right}' must appear exactly once in solution.code (found {code.count(right)})")
        out = out.replace(right, f"[[{n}]]", 1)
    blanks["code"] = out
    return data
