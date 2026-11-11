"""Prompt `checker` (checker.txt): a strict reviewer, 10 checks, BEFORE students see a question.

Run it on a DIFFERENT provider from the one that wrote the content (call_llm(avoid=...)),
so a model never checks its own work. Temperature 0.2. Replaces the old `question_check`.
Code correctness is already proven by running it; this looks at what code can't.
"""
import json
import re

from app.llm import prompts

NAME = "checker"
TEMPERATURE = 0.2
CHECKS = ("statement_clear", "examples_correct", "complexity_correct", "steps_order", "answers_correct",
          "one_right_option", "no_spoilers", "simple", "key_points_match", "original")


def prompt(q: dict) -> str:
    steps = {"steps": [{k: s.get(k) for k in ("stage", "label", "question", "options", "answer", "hint", "wrong", "explain") if k in s}
                       for s in q["steps"]],
             "trace": q.get("trace"), "blanks": q.get("blanks")}
    return prompts.build(
        NAME, statement=q["statement"] + f"\nInput: {q.get('input_format', '')}\nOutput: {q.get('output_format', '')}"
                                         f"\nLimits: {q.get('constraints', '')}",
        examples=json.dumps(q["examples"], ensure_ascii=False), solution_code=q["solution"]["code"],
        time=q["solution"]["time"], space=q["solution"]["space"],
        key_points=json.dumps(q["key_points"], ensure_ascii=False),
        steps_json=json.dumps(steps, ensure_ascii=False),
    )


def validate(data: dict) -> None:
    if data.get("verdict") not in ("pass", "fail"):
        raise ValueError("'verdict' must be pass or fail")
    checks = data.get("checks")
    if not isinstance(checks, list) or not all(isinstance(c, dict) for c in checks):
        raise ValueError("'checks' must be a list of objects")
    got = {c.get("name"): c for c in checks}
    missing = [n for n in CHECKS if n not in got]
    if missing:
        raise ValueError(f"'checks' must include all 10 checks; missing: {', '.join(missing)}")
    for n in CHECKS:
        if got[n].get("result") not in ("pass", "fail"):
            raise ValueError(f"check {n}: 'result' must be pass or fail")
    failed = [n for n in CHECKS if got[n]["result"] == "fail"]
    if data["verdict"] == "pass" and failed:
        raise ValueError(f"verdict is pass but these checks failed: {', '.join(failed)}. verdict must be fail")
    if data["verdict"] == "fail" and not failed:
        raise ValueError("verdict is fail but every check passed")
    fixes = data.get("fixes", [])
    if not isinstance(fixes, list) or not all(isinstance(f, dict) and str(f.get("fix", "")).strip() for f in fixes):
        raise ValueError("'fixes' must be a list of {where, problem, fix}")
    if failed and not fixes:
        raise ValueError("for every failed check, give the exact fix in 'fixes'")


def fix_notes(review: dict) -> list[str]:
    """The reviewer's fixes as short lines for the writer's next round."""
    return [f"{f.get('where', '?')}: {f.get('problem', '')} -> {f['fix']}" for f in review.get("fixes", [])]


# ---------- checks done by code (they never miss) ----------
# Clearly code, never plain English ("return the index" is fine; "cnt[i] -= 1" is not).
_CODE = re.compile(r"(\w+\[[^\]]+\]\s*[+\-*/]?=[^=]|\bdef \w+\(|[\w\]\)]\s*==\s*\w|\+=|-=|\bfor \w+ in (range|enumerate)\(|\bord\(|\w+\.\w+\([^)]*\)\s*[<>=])")


def _norm(t) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(t).lower()).split())


def code_checks(q: dict) -> dict:
    """Spoilers and repeated options, found by code. Returns {"failed": [names], "fixes": [...]}."""
    failed, fixes = set(), []
    sol_lines = [ln.strip() for ln in q["solution"]["code"].splitlines() if len(ln.strip()) >= 12]
    for n, s in enumerate(q["steps"]):
        hint = str(s.get("hint", ""))
        if _CODE.search(hint) or any(ln in hint for ln in sol_lines):
            failed.add("no_spoilers")
            fixes.append({"where": f"steps[{n}].hint", "problem": "the hint shows code", "fix": "give a nudge in words, no code"})
        opts = [_norm(o) for o in s.get("options", [])]
        for i, a in enumerate(opts):
            for j, b in enumerate(opts):
                if i < j and a and b and (a == b or a in b or b in a):
                    failed.add("one_right_option")
                    fixes.append({"where": f"steps[{n}].options", "problem": f"options {i} and {j} say the same thing",
                                  "fix": "make every wrong option a different, real mistake"})
    return {"failed": sorted(failed), "fixes": fixes}


def combine(review: dict, q: dict) -> dict:
    """The AI's review + the code checks. One failed check from either = fail."""
    extra = code_checks(q)
    if not extra["failed"]:
        return review
    out = {**review, "verdict": "fail", "checks": [dict(c) for c in review["checks"]], "fixes": list(review.get("fixes", [])) + extra["fixes"]}
    for c in out["checks"]:
        if c["name"] in extra["failed"]:
            c["result"], c["reason"] = "fail", "found by code: " + c.get("reason", "")
    return out
