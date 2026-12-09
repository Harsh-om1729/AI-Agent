"""Load the syllabus and every CHECKED question into the database.

Run after pregenerate.py (safe to run many times; it updates in place):
    .venv/bin/python scripts/seed_db.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db, init_db, now  # noqa: E402


def seed(db, root: Path = ROOT) -> dict:
    syl = json.loads((root / "data" / "syllabus.json").read_text(encoding="utf-8"))
    cf_path = root / "data" / "codeforces_links.json"
    cf = json.loads(cf_path.read_text(encoding="utf-8"))["patterns"] if cf_path.exists() else {}
    stamp = now()
    loaded = skipped = 0
    for t in syl["topics"]:
        db.execute("INSERT INTO topics (id, name, order_no, updated_at) VALUES (?, ?, ?, ?)"
                   " ON CONFLICT(id) DO UPDATE SET name = excluded.name, order_no = excluded.order_no, updated_at = excluded.updated_at",
                   (t["id"], t["name"], t["order"], stamp))
        for p in t["patterns"]:
            db.execute("INSERT INTO patterns (id, topic_id, name, order_no, updated_at) VALUES (?, ?, ?, ?, ?)"
                       " ON CONFLICT(id) DO UPDATE SET name = excluded.name, order_no = excluded.order_no, updated_at = excluded.updated_at",
                       (p["id"], t["id"], p["name"], p["order"], stamp))
            for f in p["families"]:
                db.execute("INSERT INTO families (id, pattern_id, name, order_no, updated_at) VALUES (?, ?, ?, ?, ?)"
                           " ON CONFLICT(id) DO UPDATE SET name = excluded.name, order_no = excluded.order_no, updated_at = excluded.updated_at",
                           (f["id"], p["id"], f["name"], f["order"], stamp))
                for q in f["questions"]:
                    path = root / "data" / "questions" / f"{q['id']}.json"
                    if not path.exists():
                        skipped += 1
                        continue
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if not data.get("checked"):
                        skipped += 1
                        continue
                    links = [link for link in data.get("practice_links", []) if link.get("site") != "Codeforces"]
                    for c in cf.get(p["id"], []):
                        links.append({"site": "Codeforces", "url": c["url"], "label": f"{c['name']} · rating {c['rating']}"})
                    data["practice_links"] = links
                    db.execute(
                        "INSERT INTO questions (id, family_id, order_in_family, difficulty, title, data_json, checked, updated_at)"
                        " VALUES (?, ?, ?, ?, ?, ?, 1, ?)"
                        " ON CONFLICT(id) DO UPDATE SET family_id = excluded.family_id, order_in_family = excluded.order_in_family,"
                        " difficulty = excluded.difficulty, title = excluded.title, data_json = excluded.data_json,"
                        " checked = 1, updated_at = excluded.updated_at",
                        (q["id"], f["id"], q["order"], q["difficulty"], q["title"], json.dumps(data, ensure_ascii=False), data.get("updated_at", stamp)),
                    )
                    loaded += 1
    return {"loaded": loaded, "not_ready": skipped}


if __name__ == "__main__":
    init_db()
    with get_db() as db:
        r = seed(db)
    print(f"Loaded {r['loaded']} checked questions. {r['not_ready']} ideas not generated/checked yet.")
<<<<<<< HEAD
    # The revision problem list (DSA.md): data/problems/*.json
    from scripts.problems import seed as seed_problems
    with get_db() as db:
        pr = seed_problems(db)
    print(f"Loaded {pr['loaded']} problems for revision." + (f" Skipped {len(pr['skipped'])}." if pr["skipped"] else ""))
    # Rebuild the doubt-helper index so it matches the questions we just loaded.
    from scripts.build_index import build_index
    try:
        with get_db() as db:
            n = build_index(db)
        print(f"Saved {n} chunks for the doubt helper.")
    except RuntimeError as err:
        print(f"Doubt helper index skipped: {err}")
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
