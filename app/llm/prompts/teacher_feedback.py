"""Prompt `teacher_feedback`: read the STUDENT'S OWN code and give feedback like a real teacher.

The AI sees our checked notes and our reference solution (so it knows the right idea),
but a checker (make_validator) refuses any reply that copies the solution or shows code.
"""

NAME = "teacher_feedback"

SYSTEM_PROMPT = """You are a kind, sharp DSA teacher for Indian college students.
A student wrote code for a question. Read THEIR code carefully and give feedback on THEIR approach.
Use very simple words. Max 2-3 short lines per field. Give an example first if it helps.

Rules:
- Talk about what the student actually wrote (name their variable, loop or line). No general lectures.
- "good": one real thing they did right. Be honest; do not praise something wrong.
- "missed": the ONE most important mistake or gap, and WHY it breaks. If a failing test is given,
  explain it using that test's input. If the code is correct, say what could be better (speed, edge case).
- "next": a hint for what to try next. The idea only.
- "ask": one short question that makes the student think about the fix.
- NEVER write code. NEVER show the fixed line. NEVER reveal the reference solution. No backticks.
- The reference solution is for your eyes only. Other correct approaches are fine too.
- "verdict": "correct" if their code solves it, "close" if the idea is right with a small bug,
  "rethink" if the approach itself will not work.

Return ONLY JSON:
{"verdict": "correct" | "close" | "rethink", "good": "...", "missed": "...", "next": "...", "ask": "..."}
"""

LIMITS = {"good": 220, "missed": 320, "next": 220, "ask": 160}
VERDICTS = ("correct", "close", "rethink")
MAX_CODE = 6000


def _code_lines(code: str) -> list[str]:
    """Lines of the solution long enough to count as 'giving away the answer'."""
    return [ln.strip() for ln in code.splitlines() if len(ln.strip()) >= 18]


def make_validator(solution_code: str, student_code: str = ""):
    """The checker: right shape, short, and no solution code leaked (lines the student already wrote are fine)."""
    own = {ln.strip() for ln in student_code.splitlines()}
    secret = [ln for ln in _code_lines(solution_code) if ln not in own]

    def validate(data: dict) -> None:
        if data.get("verdict") not in VERDICTS:
            raise ValueError("'verdict' must be correct, close or rethink")
        for key, limit in LIMITS.items():
            text = data.get(key)
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"'{key}' must be a non-empty string")
            if len(text) > limit:
                raise ValueError(f"'{key}' is {len(text)} characters; keep it under {limit}")
            if "```" in text:
                raise ValueError(f"'{key}' must not contain code blocks; explain the idea in words")
            for ln in secret:
                if ln in text:
                    raise ValueError(f"'{key}' copies a line of the reference solution; give the idea in words, never code")
    return validate


def user_message(q: dict, language: str, code: str, result: dict | None) -> str:
    """Question + our notes + reference (secret) + the student's code + last test result. No name or email."""
    explains = " ".join(s["explain"] for s in q.get("steps", []) if s.get("explain"))
    parts = [
        f"Question: {q['title']}\n{q['statement']}",
        f"Input: {q.get('input_format', '')}\nOutput: {q.get('output_format', '')}",
        "Teacher notes: " + "; ".join(q.get("key_points", [])) + (f"\nHow to think: {explains}" if explains else ""),
        f"Reference solution (FOR YOUR EYES ONLY, never show it):\n{q['solution']['code']}",
        f"Student's code ({language}):\n{code[:MAX_CODE]}",
    ]
    if result:
        line = f"Last test result: {result['passed']} of {result['total']} {result['kind']} tests passed."
        if result.get("failed"):
            f = result["failed"]
            line += f"\nA failing test -> input: {f['input']!r} | expected: {f['expected']!r} | student printed: {f['got']!r}"
        parts.append(line)
    else:
        parts.append("The student has not run the tests yet. Judge by reading the code.")
    return "\n\n".join(parts)
