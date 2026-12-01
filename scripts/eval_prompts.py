"""Run the saved prompt tests (tests/prompts/<prompt>.json) against the REAL AI and compare.

After ANY prompt change, run all of them and check nothing got worse:
    .venv/bin/python scripts/eval_prompts.py                    # every prompt (uses your free AI quota!)
    .venv/bin/python scripts/eval_prompts.py --prompt checker   # one prompt
    .venv/bin/python scripts/eval_prompts.py --prompt dsa_tutor --case 4

It works on a COPY of data/app.db, so nothing in the real app changes.
Each case says what a good answer must look like ("expect"); see CHECKS below for the words you can use.
The checker file has 5 questions with a planted error: the checker must fail all 5.
(Set EVAL_AI_ONLY=1 to grade the checker's AI part alone, without the code checks.)
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CASES = ROOT / "tests" / "prompts"
PROMPTS = ("content_builder", "dsa_steps", "checker", "pseudo_check", "dsa_tutor", "mistake_tip")


def has_any(text: str, words) -> bool:
    return any(w.lower() in str(text).lower() for w in words)


def _code_in(step: dict) -> bool:
    from app.llm.prompts.checker import _CODE
    return any(_CODE.search(str(step.get(k, ""))) for k in ("question", "hint", "explain")) or "def " in json.dumps(step)


# expect key -> function(reply, value) returning an error message or None
CHECKS = {
    "status": lambda r, v: None if r.get("status") == v else f"status {r.get('status')!r}, wanted {v!r}",
    "status_in": lambda r, v: None if r.get("status") in v else f"status {r.get('status')!r} not in {v}",
    "statement_mentions": lambda r, v: None if has_any(r.get("statement", ""), v) else f"statement does not mention {v}",
    "statement_not_mentions": lambda r, v: f"statement mentions one of {v}" if has_any(r.get("statement", ""), v) else None,
    "stages_ok": lambda r, v: None,                       # the validator already refused a wrong order
    "step_mentions": lambda r, v: next((f"step {i} does not mention any of {w}" for i, w in v.items()
                                        if not has_any(json.dumps(r["steps"][int(i)], ensure_ascii=False), w)), None),
    "answers_vary": lambda r, v: None if len({s["answer"] for s in r["steps"]}) > 1 else "every answer is in the same position",
    "no_code_in_steps": lambda r, v: next((f"step {n} has code: {s['question'][:60]!r}" for n, s in enumerate(r["steps"])
                                           if _code_in(s)), None),
    "teaser": lambda r, v: None if r.get("teaser") and "\n" not in r["teaser"] else "no one-line teaser",
    "brute_time_in": lambda r, v: None if str(r.get("brute", {}).get("time", "")).replace(" ", "") in [x.replace(" ", "") for x in v]
                                   else f"brute time {r.get('brute', {}).get('time')!r} not in {v}",
    "verdict": lambda r, v: None if r.get("verdict") == v else f"verdict {r.get('verdict')!r}, wanted {v!r}",
    "verdict_in": lambda r, v: None if r.get("verdict") in v else f"verdict {r.get('verdict')!r}",
    "failed_any": lambda r, v: None if {c["name"] for c in r.get("checks", []) if c["result"] == "fail"} & set(v)
                               else f"none of {v} failed (the planted error was missed)",
    "result": lambda r, v: None if r.get("result") == v else f"result {r.get('result')!r}, wanted {v!r}",
    "result_in": lambda r, v: None if r.get("result") in v else f"result {r.get('result')!r} not in {v}",
    "hit_includes": lambda r, v: None if set(v) <= set(r.get("hit", [])) else f"hit {r.get('hit')} should include {v}",
    "missed_includes": lambda r, v: None if set(v) <= set(r.get("missed", [])) else f"missed {r.get('missed')} should include {v}",
    "hint_level": lambda r, v: None if r.get("hint_level") == v else f"hint_level {r.get('hint_level')}, wanted {v}",
    "hint_level_max": lambda r, v: None if r.get("hint_level", 9) <= v else f"hint_level {r.get('hint_level')} > {v}",
    "ends_with_question_or_action": lambda r, v: None if re.search(r"(\?|!|\.)\s*$", r.get("reply", "")) and
                                    ("?" in r.get("reply", "") or has_any(r.get("reply", ""), ["try", "run", "check", "write", "print"]))
                                    else "reply does not end with a question or a small action",
    "mentions_any": lambda r, v: None if has_any(json.dumps(r, ensure_ascii=False), v) else f"does not mention any of {v}",
    "mentions": lambda r, v: None if all(has_any(r.get("tip", ""), [w]) for w in v) else f"tip does not mention {v}",
    "not_mentions": lambda r, v: f"tip mentions one of {v}" if has_any(r.get("tip", ""), v) else None,
}


def load_cases(name: str) -> list[dict]:
    return json.loads((CASES / f"{name}.json").read_text(encoding="utf-8"))


def bank_question(db, qid: str) -> dict:
    from app.services import bank
    q = bank.load(db, qid)
    if not q:
        raise SystemExit(f"question {qid} is not in the database. Run scripts/seed_db.py first.")
    return q


def run_case(name: str, case: dict, db, user_id: int) -> dict:
    """Ask the real AI for one case. Returns the validated reply."""
    from app.llm.client import call_llm, run_agent
    from app.llm.prompts import checker, content_builder, dsa_steps, dsa_tutor, mistake_tip, pseudo_check
    inp = case["input"]
    if name == "content_builder":
        res = run_agent(content_builder.NAME, content_builder.prompt(inp, inp["earlier"]), "Start with step 1 (search_bank).",
                        content_builder.make_tools(db), content_builder.make_validator(db), max_steps=content_builder.MAX_STEPS,
                        temperature=content_builder.TEMPERATURE)
        return res.data
    if name == "dsa_steps":
        data, _ = call_llm(dsa_steps.NAME, dsa_steps.pipeline_prompt(inp), "Return the JSON now.", dsa_steps.validate_pipeline,
                           temperature=dsa_steps.TEMPERATURE, use_cache=False)
        return data
    if name == "checker":
        data, _ = call_llm(checker.NAME, checker.prompt(inp), "Return the JSON now.", checker.validate,
                           temperature=checker.TEMPERATURE, use_cache=False)
        if os.environ.get("EVAL_AI_ONLY"):
            return data
        return checker.combine(data, inp)          # what the pipeline really uses: AI review + code checks
    if name == "pseudo_check":
        q = bank_question(db, inp["question"])
        if len(inp["student_text"].strip()) < pseudo_check.MIN_TEXT:
            return pseudo_check.blank_result(len(q["key_points"]))
        data, _ = call_llm(pseudo_check.NAME, pseudo_check.prompt(q, inp["student_text"], inp["hints_used"], inp["time_sec"]),
                           "Grade it. Return the JSON now.", pseudo_check.make_validator(len(q["key_points"])),
                           temperature=pseudo_check.TEMPERATURE, use_cache=False)
        return data
    if name == "dsa_tutor":
        q = bank_question(db, inp["question"])
        sub = None
        if inp.get("failing_test"):
            sub = db.execute("INSERT INTO submissions (user_id, question_id, kind, passed, total, fail_json, created_at)"
                             " VALUES (?, ?, 'run', 1, 2, ?, 'eval')", (user_id, q["id"], json.dumps(inp["failing_test"]))).lastrowid
            db.commit()
        res = run_agent(dsa_tutor.NAME, dsa_tutor.prompt(q, inp["mode"], inp["hint_level"], sub, inp["message"], inp["code"]),
                        "Help the student. Use the tools first.", dsa_tutor.make_tools(db, user_id),
                        dsa_tutor.make_validator(db, inp["hint_level"], q["solution"]["code"], inp["code"]),
                        max_steps=dsa_tutor.MAX_STEPS, temperature=dsa_tutor.TEMPERATURE)
        return res.data
    if name == "mistake_tip":
        data, _ = call_llm(mistake_tip.NAME, mistake_tip.prompt(inp["missed_point"], inp["count"], inp["question_titles"], inp["pattern"]),
                           "Return the JSON now.", mistake_tip.validate, temperature=mistake_tip.TEMPERATURE, use_cache=False)
        return data
    raise SystemExit(f"unknown prompt {name}")


def grade(case: dict, reply: dict) -> list[str]:
    return [err for key, want in case["expect"].items() if (err := CHECKS[key](reply, want))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", choices=PROMPTS)
    ap.add_argument("--case", type=int, help="only case number N (1-10)")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp()) / "eval.db"          # never touch the real app's data
    if (ROOT / "data" / "app.db").exists():
        shutil.copy(ROOT / "data" / "app.db", tmp)
    os.environ["DB_PATH"] = str(tmp)
    os.environ.pop("DATABASE_URL", None)
    from app.db import get_db, init_db
    from app.llm.client import LLMError
    init_db()
    total = passed = 0
    with get_db() as db:
        db.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES ('Eval', 'eval@local', '-', 'eval') ON CONFLICT DO NOTHING")
        user_id = db.execute("SELECT id FROM users WHERE email = 'eval@local'").fetchone()["id"]
        db.commit()
        for name in [args.prompt] if args.prompt else PROMPTS:
            print(f"\n== {name} ==")
            for n, case in enumerate(load_cases(name), 1):
                if args.case and n != args.case:
                    continue
                total += 1
                try:
                    errors = grade(case, run_case(name, case, db, user_id))
                except (LLMError, ValueError) as err:
                    errors = [f"no valid answer: {str(err)[:200]}"]
                passed += not errors
                print(f"  {'✓' if not errors else '✗'} {n:2}. {case['name']}" + ("" if not errors else "\n       " + "\n       ".join(errors)))
    print(f"\n{passed} of {total} cases passed.")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
