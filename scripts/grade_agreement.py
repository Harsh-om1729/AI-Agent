"""Does pseudo_check grade like a human? Goal: agree with the humans on at least 85% of answers.

1. Collect 20 real student answers in tests/prompts/pseudo_check_human.csv (one row each):
       question_id,student_text,grader1,grader2,grader3
   Each grader writes remembered, partly or forgot (3 students grade by hand, without seeing each other).
2. Run:  .venv/bin/python scripts/grade_agreement.py
   The humans' answer = the majority of the 3 (a 1-1-1 split is skipped). Then pseudo_check grades the
   same text with the real AI, and we print how often it agrees. Works on a copy of the database.
"""
import csv
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CSV = ROOT / "tests" / "prompts" / "pseudo_check_human.csv"
TARGET = 0.85
RESULTS = ("remembered", "partly", "forgot")


def majority(grades: list[str]) -> str | None:
    top, n = Counter(g.strip().lower() for g in grades if g.strip()).most_common(1)[0]
    return top if n >= 2 and top in RESULTS else None


def main() -> None:
    rows = list(csv.DictReader(CSV.open(encoding="utf-8")))
    if not rows:
        raise SystemExit(f"No answers yet. Add 20 hand-graded answers to {CSV.relative_to(ROOT)} first (see the header).")
    tmp = Path(tempfile.mkdtemp()) / "agree.db"
    shutil.copy(ROOT / "data" / "app.db", tmp)
    os.environ["DB_PATH"] = str(tmp)
    from app.db import get_db
    from app.llm.client import call_llm
    from app.llm.prompts import pseudo_check
    from app.services import bank
    agree = counted = 0
    with get_db() as db:
        for n, row in enumerate(rows, 1):
            human = majority([row["grader1"], row["grader2"], row["grader3"]])
            if not human:
                print(f"  -  {n:2}. humans did not agree, skipped")
                continue
            q = bank.load(db, row["question_id"])
            if len(row["student_text"].strip()) < pseudo_check.MIN_TEXT:
                ai = pseudo_check.blank_result(len(q["key_points"]))["result"]
            else:
                ai = call_llm(pseudo_check.NAME, pseudo_check.prompt(q, row["student_text"], 0, 0), "Grade it. Return the JSON now.",
                              pseudo_check.make_validator(len(q["key_points"])), temperature=pseudo_check.TEMPERATURE, use_cache=False)[0]["result"]
            counted += 1
            agree += ai == human
            print(f"  {'✓' if ai == human else '✗'} {n:2}. humans: {human:10}  AI: {ai}")
    rate = agree / counted if counted else 0
    print(f"\nAgreement: {agree}/{counted} = {rate:.0%} (goal {TARGET:.0%}) -> {'OK' if rate >= TARGET else 'improve the prompt'}")


if __name__ == "__main__":
    main()
