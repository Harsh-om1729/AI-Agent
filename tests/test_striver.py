"""Striver A2Z sheet in the tracker: titles + links only, credited, ticks/notes like the other sheets."""
import json
import re

from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.services import sheets

SIGNUP = {"name": "Meera", "email": "meera@example.com", "password": "secret123"}


def test_the_saved_list_is_titles_and_links_only():
    d = json.loads((config.DATA_DIR / "sheets" / "striver_a2z.json").read_text(encoding="utf-8"))
    assert "Striver" in d["credit"] and len(d["items"]) == 402
    allowed = {"id", "order", "title", "step", "step_title", "topic", "difficulty", "url"}
    for it in d["items"]:
        assert set(it) == allowed                                    # no statements, no copied text
        host = re.sub(r"^https://(www\.)?", "", it["url"]).split("/")[0]
        assert host.endswith(("takeuforward.org", "leetcode.com", "geeksforgeeks.org")), it["url"]
    assert len({it["id"] for it in d["items"]}) == 402


def test_browse_tick_and_note():
    with TestClient(app) as c:
        s = c.get("/api/dsa/sheets/striver").json()                  # no login needed to browse
        assert s["total"] == 402 and s["topics"][0]["name"] == "Step 1 · Beginner Problems" and "Striver" in s["credit"]
        key = s["topics"][0]["items"][0]["key"]
        assert key.startswith("s:a2z-")
        assert c.post("/api/dsa/progress", json={"key": key, "status": "done"}).status_code == 401
        c.post("/api/auth/signup", json=SIGNUP)
        r = c.post("/api/dsa/progress", json={"key": key, "status": "done"}).json()
        assert r["status"] == "done" and r["xp_earned"] == sheets.XP_TICK
        assert c.post("/api/dsa/notes", json={"key": key, "body": "print rows with a nested loop"}).status_code == 200
        s = c.get("/api/dsa/sheets/striver").json()
        first = s["topics"][0]["items"][0]
        assert s["done"] == 1 and first["status"] == "done" and first["note"].startswith("print rows")
        assert c.post("/api/dsa/progress", json={"key": "s:a2z-99999", "status": "done"}).status_code == 404
        assert any(q["title"] == first["title"] for q in c.get("/api/dsa/quiz").json()["questions"])   # notes feed the recall quiz
