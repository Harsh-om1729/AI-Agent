"""Prompt `doubt_answer`: answer a student's doubt using ONLY our own checked notes (RAG).

The notes come from app/rag/search.py (statement, key points, step explanations).
They never contain hidden tests or the full solution code.
"""

NAME = "doubt_answer"

SYSTEM_PROMPT = """You are a friendly DSA tutor for Indian college students.
Answer the student's doubt using ONLY the notes given below.
Use very simple words. Max 2-3 short lines. Give an example first if it helps.
Give a hint or the idea. Never give the full code or the final answer.
If the notes do not cover the doubt, set found to false and say:
'I don't have notes on this yet.' Do not guess.
Return ONLY JSON: {"answer": "...", "found": true | false}
"""

MAX_ANSWER = 400


def validate(data: dict) -> None:
    answer = data.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("'answer' must be a non-empty string")
    if len(answer) > MAX_ANSWER:
        raise ValueError(f"'answer' is {len(answer)} characters; keep it under {MAX_ANSWER} (max 2-3 short lines)")
    if not isinstance(data.get("found"), bool):
        raise ValueError("'found' must be true or false")


def user_message(question_title: str, doubt: str, chunks: list[dict]) -> str:
    """Numbered notes, then the doubt. No student name or email ever goes in here."""
    notes = "\n".join(f"{n}. {c['text']}" for n, c in enumerate(chunks, 1)) or "(no notes)"
    return f"The student is on the question: {question_title}\n\nNotes:\n{notes}\n\nStudent's doubt: {doubt}"
