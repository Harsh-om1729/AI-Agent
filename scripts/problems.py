"""The problem list (DSA.md): data/problems/<id>.json -> checks -> database.

    .venv/bin/python scripts/problems.py check            # code checks on every file (no AI)
    .venv/bin/python scripts/problems.py fill [--limit 5] # AI writes summary/key points for stub files, checker on another provider
    .venv/bin/python scripts/problems.py seed             # load checked problems into the database (seed_db.py also does this)

A STUB is a file you write by hand with only: id, title, link, topic, pattern, difficulty. `fill` adds the rest.
Never copy a problem statement: the summary is our own words, the link points to the original site.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db, init_db, now  # noqa: E402

NEED = ("id", "title", "link", "topic", "pattern", "difficulty")
DIFF = ("Easy", "Medium", "Hard")


def files(root: Path = ROOT) -> list[Path]:
    return sorted((root / "data" / "problems").glob("*.json"))


def code_checks(p: dict) -> list[str]:
    """Problems a program can find. Empty list = fine."""
    bad = [f"missing {k}" for k in NEED if not str(p.get(k, "")).strip()]
    if bad:
        return bad
    if not p["link"].startswith("https://"):
        bad.append("link must start with https://")
    if p["difficulty"] not in DIFF:
        bad.append("difficulty must be Easy, Medium or Hard")
    s = p.get("summary", "")
    if not s or len(s) > 240:
        bad.append("summary: 1-2 short lines")
    kp = p.get("key_points") or []
    if not 3 <= len(kp) <= 5:
        bad.append("key_points: 3 to 5")
    bad += [f"key point too long: {k}" for k in kp if len(k.split()) > 16]
    r = p.get("recall") or {}
    po, co = r.get("pattern_options") or [], r.get("complexity_options") or []
    if len(po) != 3 or len({x.lower() for x in po}) != 3:
        bad.append("recall.pattern_options: 3 different")
    elif p["pattern"] not in po:
        bad.append("recall.pattern_options must include the pattern")
    if len(co) != 3 or len({x.lower() for x in co}) != 3:
        bad.append("recall.complexity_options: 3 different")
    elif r.get("complexity") not in co:
        bad.append("recall.complexity must be one of complexity_options")
    return bad


def seed(db, root: Path = ROOT) -> dict:
    loaded, skipped = 0, []
    seen = set()
    for f in files(root):
        p = json.loads(f.read_text(encoding="utf-8"))
        bad = code_checks(p)
        if bad or not p.get("checked"):
            skipped.append(f"{f.stem}: {'; '.join(bad) or 'not checked yet'}")
            continue
        seen.add(p["id"])
        db.execute("INSERT INTO problems (id, title, link, topic, pattern, difficulty, data_json, checked, order_no, updated_at)"
                   " VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?) ON CONFLICT(id) DO UPDATE SET title = excluded.title, link = excluded.link,"
                   " topic = excluded.topic, pattern = excluded.pattern, difficulty = excluded.difficulty, data_json = excluded.data_json,"
                   " checked = 1, order_no = excluded.order_no, updated_at = excluded.updated_at",
                   (p["id"], p["title"], p["link"], p["topic"], p["pattern"], p["difficulty"], json.dumps(p, ensure_ascii=False),
                    p.get("order", 9999), p.get("updated_at", now())))
        loaded += 1
    # a file that was removed (or failed its checks) is hidden, not deleted: students may have it in their list
    marks = ",".join("?" * len(seen))
    db.execute(f"UPDATE problems SET checked = 0 WHERE id NOT IN ({marks})" if seen else "UPDATE problems SET checked = 0", list(seen))
    return {"loaded": loaded, "skipped": skipped}


def fill(limit: int = 0) -> None:
    """AI fills stub files: key_points_fill writes, problem_check (another provider) must say ok."""
    from app.llm.client import LLMError, call_llm, checker_providers
    from app.llm.prompts import key_points_fill, problem_check
    made = 0
    for f in files():
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("checked") or p.get("summary"):
            continue
        if limit and made >= limit:
            break
        print(f"[{p['id']}] {p['title']} ...", flush=True)
        try:
            d, used = call_llm(key_points_fill.NAME, key_points_fill.prompt(p), "Return the JSON now.",
                               key_points_fill.make_validator(p["pattern"]), temperature=key_points_fill.TEMPERATURE)
            p.update(summary=d["summary"].strip(), key_points=[k.strip() for k in d["key_points"]],
                     recall={"pattern_options": d["pattern_options"], "complexity_options": d["complexity_options"], "complexity": d["time"]})
            bad = code_checks(p)
            if bad:
                print("    ✗ code checks:", "; ".join(bad))
                continue
            c, _ = call_llm(problem_check.NAME, problem_check.prompt(p), "Check it. Return the JSON now.", problem_check.validate,
                            temperature=problem_check.TEMPERATURE, use_cache=False, providers=checker_providers(used))
        except LLMError as err:
            print("    ✗", str(err)[:200])
            continue
        if not c["ok"]:
            print("    ✗ checker:", " | ".join(c["fixes"])[:300])
            p["checker_fixes"] = c["fixes"]
        else:
            p.update(checked=True, reviewed=False, updated_at=date.today().isoformat())
            made += 1
            print("    ✓ checked")
        f.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("check", "fill", "seed"))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.action == "check":
        n = 0
        for f in files():
            bad = code_checks(json.loads(f.read_text(encoding="utf-8")))
            if bad:
                n += 1
                print(f"✗ {f.stem}: {'; '.join(bad)}")
        print(f"{len(files())} files, {n} with problems.")
    elif a.action == "fill":
        fill(a.limit)
    else:
        init_db()
        with get_db() as db:
            r = seed(db)
        print(f"Loaded {r['loaded']} problems.", *("\n  skipped " + s for s in r["skipped"]))
