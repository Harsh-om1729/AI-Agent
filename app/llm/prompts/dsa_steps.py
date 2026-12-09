<<<<<<< HEAD
"""Guided steps: the 5 stages understand -> brute_force -> cost -> key_insight -> right_tool.

Two prompts share the checks in this file:
- dsa_steps.txt    (NAME)       pregenerate.py: steps for a question the content builder already solved.
- pasted_steps.txt (LIVE_NAME)  a student pastes any problem: the whole thing (statement, steps, solution).

The AI writes the spec format {"stage", "answer_index", "wrong": {"1": "...", "2": "..."}}.
normalize_step() turns it into what the page uses: {"label", "answer", "wrong", "wrong_by"}.
Old questions (label / answer / wrong text) still pass, unchanged.
"""
import json

from app.llm import prompts

NAME = "dsa_steps"
LIVE_NAME = "pasted_steps"
STAGES = {
    "understand": "Understand the question",
    "brute_force": "Brute force first",
    "cost": "Check the cost",
    "key_insight": "Find the key insight",
    "right_tool": "Pick the right tool",
}
TEMPERATURE = 0.5


def live_prompt() -> str:
    return prompts.build(LIVE_NAME)


def pipeline_prompt(q: dict, fix_notes: list[str] | None = None) -> str:
    """The prompt for one solved bank question (the content builder's output)."""
    return prompts.build(
        NAME,
        statement=q["statement"],
        examples=json.dumps(q["examples"], ensure_ascii=False),
        solution_code=q["solution"]["code"],
        time=q["solution"]["time"], space=q["solution"]["space"],
        key_points=json.dumps(q["key_points"], ensure_ascii=False),
        fix_notes=_notes(fix_notes),
    )


def _notes(fix_notes: list[str] | None) -> str:
    if not fix_notes:
        return ""
    return "\nA REVIEWER FOUND THESE PROBLEMS IN YOUR LAST VERSION. FIX THEM:\n- " + "\n- ".join(fix_notes) + "\n"


def normalize_step(s: dict, n: int) -> None:
    """Spec format -> page format, in place. Raises ValueError with a clear message."""
    if "answer_index" in s and "answer" not in s:
        s["answer"] = s["answer_index"]
    if "stage" in s:
        if s["stage"] not in STAGES:
            raise ValueError(f"step {n} 'stage' must be one of {', '.join(STAGES)}")
        s["label"] = STAGES[s["stage"]]
    wrong = s.get("wrong")
    if isinstance(wrong, dict):
        fix_answer(s)
        if not isinstance(s.get("answer"), int) or isinstance(s.get("answer"), bool) or s["answer"] not in (0, 1, 2):
            raise ValueError(f"step {n} 'answer_index' must be 0, 1 or 2")
        need = {str(k) for k in range(3) if k != s["answer"]}
        if set(map(str, wrong)) != need:
            raise ValueError(f"step {n} 'wrong' must have one line for each WRONG option: keys {sorted(need)}")
        by = [None, None, None]
        for k, text in wrong.items():
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"step {n} 'wrong' line for option {k} is empty")
            by[int(k)] = text.strip()
        s["wrong_by"] = by
        s["wrong"] = next(t for t in by if t)


def _normalize_mcq(item: dict) -> None:
    if "answer_index" in item and "answer" not in item:
        item["answer"] = item["answer_index"]
=======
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
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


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
<<<<<<< HEAD
        normalize_step(s, n)
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        for key in ("label", "question", "options", "answer", "hint", "wrong", "explain"):
            if key not in s:
                raise ValueError(f"step {n} is missing '{key}'")
        if not isinstance(s["options"], list) or len(s["options"]) != 3:
            raise ValueError(f"step {n} must have exactly 3 options")
        fix_answer(s)
        if s["answer"] not in (0, 1, 2) or isinstance(s["answer"], bool):
            raise ValueError(f"step {n} 'answer' must be the number 0, 1 or 2 (got {s['answer']!r})")
<<<<<<< HEAD
    check_stage_order(steps)
    if "teaser" in data and (not isinstance(data["teaser"], str) or len(data["teaser"]) > 200):
        raise ValueError("'teaser' must be one short line")
    for key in ("example_why", "input_format", "sample_input", "sample_output"):  # optional extras
        if key in data and not isinstance(data[key], str):
            raise ValueError(f"'{key}' must be a string")
    _validate_brute(data.get("brute"))
=======
    for key in ("example_why", "input_format", "sample_input", "sample_output"):  # optional extras
        if key in data and not isinstance(data[key], str):
            raise ValueError(f"'{key}' must be a string")
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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


<<<<<<< HEAD
def check_stage_order(steps: list[dict]) -> None:
    """New-format steps must come in the 5 stages, in order. Old label-only questions are left alone."""
    if any("stage" in s for s in steps):
        got = [s.get("stage") for s in steps]
        if got != list(STAGES):
            raise ValueError(f"steps must be in this order of stages: {', '.join(STAGES)} (got {got})")


def validate_pipeline(data: dict) -> None:
    """dsa_steps.txt reply: 5 steps (+ teaser, brute, trace, blanks). The solution comes from the content builder."""
    steps = data.get("steps")
    if not isinstance(steps, list) or len(steps) != 5:
        raise ValueError("'steps' must be a list of exactly 5 items")
    for n, s in enumerate(steps, 1):
        if not isinstance(s, dict):
            raise ValueError(f"step {n} must be an object")
        normalize_step(s, n)
        for key in ("label", "question", "options", "answer", "hint", "wrong", "explain"):
            if key not in s:
                raise ValueError(f"step {n} is missing '{key}'")
        _check_mcq(s, f"step {n}")
        for key in ("question", "hint", "explain"):
            if len(str(s[key])) > 300:
                raise ValueError(f"step {n} '{key}' is too long: max 2-3 short lines")
    check_stage_order(steps)
    if not isinstance(data.get("teaser"), str) or not data["teaser"].strip() or len(data["teaser"]) > 200:
        raise ValueError("'teaser' must be one short line")
    b = data.get("brute")
    if not isinstance(b, dict) or not all(str(b.get(k, "")).strip().upper().startswith("O(") for k in ("time", "space")):
        raise ValueError("'brute' must be {\"time\": \"O(...)\", \"space\": \"O(...)\"}")
    _validate_trace(data.get("trace"))
    _validate_blanks(data.get("blanks"))


def make_pipeline_validator(solution_code: str):
    """validate_pipeline + "Build the code" must use real pieces of OUR solution.
    It is a bonus game, so wrong pieces are dropped (never the whole question): we keep only the items whose
    right option appears exactly once in the solution, in code order; none left = no game."""
    def validate(data: dict) -> None:
        validate_pipeline(data)
        blanks = data.get("blanks")
        if not blanks:
            return
        keep, last = [], -1
        for it in blanks["items"]:
            right = str(it["options"][it["answer"]])
            at = solution_code.find(right)
            if len(right.strip()) >= 3 and solution_code.count(right) == 1 and at > last:
                keep.append(it)
                last = at
        if keep:
            data["blanks"] = {"items": keep}
        else:
            data.pop("blanks")
    return validate


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD
    _normalize_mcq(item)
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    if not isinstance(item.get("options"), list) or len(item["options"]) != 3:
        raise ValueError(f"{where} must have exactly 3 options")
    fix_answer(item)
    if item.get("answer") not in (0, 1, 2) or isinstance(item.get("answer"), bool):
        raise ValueError(f"{where} 'answer' must be the number 0, 1 or 2 (got {item.get('answer')!r})")


<<<<<<< HEAD
def _validate_brute(brute) -> None:
    """Optional 'Brute force first' part: one multiple-choice question + its time and space."""
    if brute is None:
        return
    if not isinstance(brute, dict):
        raise ValueError("'brute' must be an object")
    keys = ("time", "space")
    if "question" in brute or "options" in brute:          # older questions: a separate brute-force MCQ
        _check_mcq(brute, "brute")
        keys = ("question", "explain", "time", "space")
    for key in keys:
        if not isinstance(brute.get(key), str) or not brute[key].strip():
            raise ValueError(f"brute is missing '{key}'")
    for key in ("time", "space"):
        if not brute[key].strip().upper().startswith("O("):
            raise ValueError(f"brute '{key}' must look like O(n^2), got {brute[key]!r}")


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
