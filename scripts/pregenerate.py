"""Make the question bank, one question at a time, and PROVE each one before saving it.

Run (from the project folder):
    .venv/bin/python scripts/pregenerate.py --topic arr          # one topic
    .venv/bin/python scripts/pregenerate.py --only arr-freq-01   # one question
    .venv/bin/python scripts/pregenerate.py                      # everything not made yet

For each idea in data/syllabus.json:
  1. AI writes the question (statement, tests, steps, solution, brute force)   -> question_fill
  2. Our code runs solution vs brute force on every test; mismatch -> AI fixes it (self-fix loop)
  3. A second AI reviews steps and wording                                       -> question_check
  4. Problems found -> one more round with the reviewer's notes
  5. Saved to data/questions/<id>.json with checked = true (or data/questions/_rejected/)

Safe to stop and run again: questions already saved are skipped (use --force to redo).
Then load them into the app:  .venv/bin/python scripts/seed_db.py
"""
import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import init_db  # noqa: E402
from app.llm.client import LLMError, call_llm  # noqa: E402
from app.llm.prompts import question_check, question_fill  # noqa: E402

OUT = ROOT / "data" / "questions"
REJECTED = OUT / "_rejected"


def ideas():
    """Yield (meta) for every question idea in the syllabus, in order."""
    syl = json.loads((ROOT / "data" / "syllabus.json").read_text(encoding="utf-8"))
    for t in syl["topics"]:
        for p in t["patterns"]:
            for f in p["families"]:
                for q in f["questions"]:
                    yield {
                        "id": q["id"], "topic_id": t["id"], "topic": t["name"], "pattern_id": p["id"], "pattern": p["name"],
                        "family_id": f["id"], "family": f["name"], "order_in_family": q["order"],
                        "title": q["title"], "difficulty": q["difficulty"], "idea": q["idea"], "leetcode": q["leetcode"],
                    }


def out_of_quota(error: str) -> bool:
    """True when EVERY provider failed because of rate/daily limits (no point trying more today)."""
    parts = error.split("All providers failed: ", 1)[-1].split(" | ")
    return bool(parts) and all(("429" in p or "413" in p or "tokens per day" in p) for p in parts)


def make_one(meta: dict) -> tuple[dict | None, list[str]]:
    """Returns (question, []) when it passed, or (None, issues)."""
    notes: list[str] = []
    for round_no in (1, 2):
        data, provider = call_llm(
            question_fill.NAME, question_fill.SYSTEM_PROMPT, question_fill.user_message(meta, notes),
            question_fill.make_validator(meta), max_tries=3,
        )
        question = {
            "id": meta["id"], "topic": meta["topic"], "pattern": meta["pattern"], "family": meta["family"],
            "family_id": meta["family_id"], "order_in_family": meta["order_in_family"],
            "title": meta["title"], "difficulty": meta["difficulty"],
            "statement": data["statement"], "input_format": data["input_format"], "output_format": data["output_format"],
            "constraints": data.get("constraints", ""), "examples": data["examples"], "tests": data["tests"],
            "steps": data["steps"], "trace": data.get("trace"), "blanks": data.get("blanks"),
            "solution": data["solution"], "brute_code": data["brute_code"], "key_points": data["key_points"],
            "practice_links": [{"site": "LeetCode", "url": meta["leetcode"], "label": "Practise similar on LeetCode"}],
            "made_by": provider, "checked": False, "updated_at": date.today().isoformat(),
        }
        review, _ = call_llm(question_check.NAME, question_check.SYSTEM_PROMPT,
                             question_check.user_message(question), question_check.validate)
        if review["ok"]:
            question["checked"] = True
            return question, []
        notes = review["issues"]
        print(f"    reviewer (round {round_no}): " + " | ".join(notes)[:300])
    return None, notes


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic", help="only this topic id, e.g. arr")
    ap.add_argument("--only", help="only this question id, e.g. arr-freq-01")
    ap.add_argument("--limit", type=int, default=0, help="stop after making this many")
    ap.add_argument("--force", action="store_true", help="redo questions that already exist")
    args = ap.parse_args()

    init_db()   # call_llm logs usage and caches in the database
    OUT.mkdir(parents=True, exist_ok=True)
    made = failed = skipped = 0
    for meta in ideas():
        if args.topic and meta["topic_id"] != args.topic:
            continue
        if args.only and meta["id"] != args.only:
            continue
        path = OUT / f"{meta['id']}.json"
        if path.exists() and not args.force:
            skipped += 1
            continue
        print(f"[{meta['id']}] {meta['title']} ...", flush=True)
        start = time.monotonic()
        try:
            question, issues = make_one(meta)
        except LLMError as err:
            if out_of_quota(str(err)):
                print("\n⏸  Free AI limit reached for today (every provider said 429 / too many tokens).")
                print("   Run the same command again tomorrow. Finished questions are kept.")
                break
            question, issues = None, [str(err)[:500]]
        secs = time.monotonic() - start
        if question:
            path.write_text(json.dumps(question, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            (REJECTED / f"{meta['id']}.json").unlink(missing_ok=True)
            print(f"    ✓ saved ({len(question['tests'])} hidden tests, {secs:.0f}s, {question['made_by']})")
            made += 1
        else:
            REJECTED.mkdir(parents=True, exist_ok=True)
            (REJECTED / f"{meta['id']}.json").write_text(json.dumps({"id": meta["id"], "issues": issues}, indent=1) + "\n")
            print(f"    ✗ not saved ({secs:.0f}s): " + " | ".join(issues)[:300])
            failed += 1
        if args.limit and made + failed >= args.limit:
            break
        time.sleep(2)   # be gentle with free API limits
    print(f"\nDone. made {made}, failed {failed}, already there {skipped}.")
    if made:
        print("Next: .venv/bin/python scripts/seed_db.py")


if __name__ == "__main__":
    main()
