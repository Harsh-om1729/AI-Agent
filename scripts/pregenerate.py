"""Make the question bank, one question at a time, and PROVE each one before saving it.

Run (from the project folder):
    .venv/bin/python scripts/pregenerate.py --topic arr          # one topic
    .venv/bin/python scripts/pregenerate.py --only arr-freq-01   # one question
    .venv/bin/python scripts/pregenerate.py                      # everything not made yet

For each idea in data/syllabus.json:
<<<<<<< HEAD
  1. Content builder AGENT writes the question, solution, brute force and tests. It can search
     our bank (duplicate? stop), run its own tests, and check the wording is simple. -> content_builder
  2. Our code PROVES it: solution AND brute force must print every expected output (else it fixes it)
  3. A second prompt turns the solved question into 5 guided steps + games                -> dsa_steps
  4. A strict checker on a DIFFERENT provider runs 10 checks                              -> checker
  5. Fails -> one more round (builder + steps) with the checker's exact fixes
  6. Saved to data/questions/<id>.json with checked = true (or data/questions/_rejected/)
=======
  1. AI writes the question (statement, tests, steps, solution, brute force)   -> question_fill
  2. Our code runs solution vs brute force on every test; mismatch -> AI fixes it (self-fix loop)
  3. A second AI reviews steps and wording                                       -> question_check
  4. Problems found -> one more round with the reviewer's notes
  5. Saved to data/questions/<id>.json with checked = true (or data/questions/_rejected/)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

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

<<<<<<< HEAD
from app.db import get_db, init_db  # noqa: E402
from app.llm.client import LLMError, call_llm, checker_providers, run_agent  # noqa: E402
from app.llm.prompts import checker, content_builder, dsa_steps  # noqa: E402
=======
from app.db import init_db  # noqa: E402
from app.llm.client import LLMError, call_llm  # noqa: E402
from app.llm.prompts import question_check, question_fill  # noqa: E402
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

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


<<<<<<< HEAD
STEP_PARTS = ("steps", "trace", "blanks", "teaser", "brute")


def make_one(meta: dict, earlier_titles: list[str] | None = None, *, providers=None, send=None, chat=None,
             search_fn=None) -> tuple[dict | None, list[str]]:
    """Returns (question, []) when it passed, or (None, reasons). Tests pass fake providers / send / chat."""
    llm = {k: v for k, v in (("providers", providers), ("send", send)) if v is not None}
    agent = {k: v for k, v in (("providers", providers), ("chat", chat)) if v is not None}
    notes: list[str] = []
    steps_notes: list[str] = []
    c = built = None
    for round_no in (1, 2):
        if c is None or notes:               # round 1, or the checker found problems in the question itself
            with get_db() as db:
                built = run_agent(content_builder.NAME, content_builder.prompt(meta, earlier_titles or [], notes),
                                  "Start with step 1 (search_bank).", content_builder.make_tools(db, search_fn),
                                  content_builder.make_validator(db), max_steps=content_builder.MAX_STEPS,
                                  temperature=content_builder.TEMPERATURE, **agent)
            c = built.data
            if c["status"] == "duplicate":
                return None, [f"duplicate of {c['duplicate_of']}"]
            if c["status"] == "needs_human":
                return None, ["needs a human: " + c["notes_for_human"]]
        # (when every fix was about the steps, the proven question is kept and only the steps are redone)
        steps, _ = call_llm(dsa_steps.NAME, dsa_steps.pipeline_prompt(c, steps_notes or notes), "Return the JSON now.",
                            dsa_steps.make_pipeline_validator(c["solution"]["code"]), temperature=dsa_steps.TEMPERATURE, **llm)
=======
def make_one(meta: dict) -> tuple[dict | None, list[str]]:
    """Returns (question, []) when it passed, or (None, issues)."""
    notes: list[str] = []
    for round_no in (1, 2):
        data, provider = call_llm(
            question_fill.NAME, question_fill.SYSTEM_PROMPT, question_fill.user_message(meta, notes),
            question_fill.make_validator(meta), max_tries=3,
        )
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        question = {
            "id": meta["id"], "topic": meta["topic"], "pattern": meta["pattern"], "family": meta["family"],
            "family_id": meta["family_id"], "order_in_family": meta["order_in_family"],
            "title": meta["title"], "difficulty": meta["difficulty"],
<<<<<<< HEAD
            "statement": c["statement"], "input_format": c["input_format"], "output_format": c["output_format"],
            "constraints": c.get("constraints", ""), "examples": c["examples"], "tests": c["tests"],
            "steps": steps["steps"], "teaser": steps["teaser"], "brute": steps["brute"],
            "trace": steps.get("trace"), "blanks": steps.get("blanks"),
            "solution": c["solution"], "brute_code": c["brute_code"], "key_points": c["key_points"],
            "practice_links": [{"site": "LeetCode", "url": meta["leetcode"], "label": "Practise similar on LeetCode"}],
            "made_by": built.provider, "checked": False, "updated_at": date.today().isoformat(),
        }
        if question["blanks"]:
            question["blanks"].pop("code", None)
            dsa_steps.build_blanks(question)      # hides the right pieces of solution.code as [[1]], [[2]]... (checked above)
        check_llm = llm if providers is not None else {**llm, "providers": checker_providers(built.provider)}
        review, _ = call_llm(checker.NAME, checker.prompt(question), "Return the JSON now.", checker.validate,
                             temperature=checker.TEMPERATURE, avoid=built.provider,
                             use_cache=False, **check_llm)   # never the writer's model; a re-check must really check again
        review = checker.combine(review, question)          # + the checks code can do for sure
        if review["verdict"] == "pass":
            question["checked"] = True
            return question, []
        all_notes = checker.fix_notes(review)
        print(f"    checker (round {round_no}): " + " | ".join(all_notes)[:300])
        # Fixes only about the steps / games -> next round redoes ONLY the steps (the question is already proven).
        steps_only = all(str(f.get("where", "")).startswith(STEP_PARTS) for f in review.get("fixes", []))
        notes, steps_notes = ([], all_notes) if steps_only else (all_notes, all_notes)
    return None, all_notes
=======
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
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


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
<<<<<<< HEAD
    titles_in_family: dict[str, list[str]] = {}
    for meta in ideas():
        earlier = titles_in_family.setdefault(meta["family_id"], [])
        here = list(earlier)
        earlier.append(meta["title"])
=======
    for meta in ideas():
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD
            question, issues = make_one(meta, here)
        except (LLMError, ValueError) as err:
            if isinstance(err, LLMError) and out_of_quota(str(err)):
=======
            question, issues = make_one(meta)
        except LLMError as err:
            if out_of_quota(str(err)):
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
