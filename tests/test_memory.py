"""Revision-first DSA (DSA.md): add problems solved anywhere, they come back on the right days."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.routers import memory as memory_router
from app.services import memory, revise, xp
from scripts import problems as problems_script

ROOT = problems_script.ROOT
SIGNUP = {"name": "Asha", "email": "asha@example.com", "password": "secret123"}
DAY = date(2026, 11, 12)


@pytest.fixture(autouse=True)
def problem_list(monkeypatch):
    with get_db() as db:
        problems_script.seed(db, ROOT)
    monkeypatch.setattr(revise, "_embed", lambda texts, embed_fn=None: [None] * len(texts))


@pytest.fixture
def client():
    with TestClient(app) as c:
        c.post("/api/auth/signup", json=SIGNUP)
        yield c


def _uid():
    with get_db() as db:
        return db.execute("SELECT id FROM users").fetchone()["id"]


# ---------- the problem files ----------

def test_every_problem_file_passes_code_checks():
    files = problems_script.files(ROOT)
    assert len(files) >= 50
    import json
    for f in files:
        assert problems_script.code_checks(json.loads(f.read_text())) == [], f.stem


def test_code_checks_catch_bad_files():
    p = {"id": "x", "title": "X", "link": "http://x", "topic": "T", "pattern": "P", "difficulty": "Okay", "summary": "",
         "key_points": ["a"], "recall": {"pattern_options": ["Q", "R", "S"], "complexity_options": ["O(n)", "O(n)", "O(1)"], "complexity": "O(2^n)"}}
    bad = " ".join(problems_script.code_checks(p))
    for word in ("https", "difficulty", "summary", "key_points", "include the pattern", "complexity_options"):
        assert word in bad


# ---------- the rules ----------

def test_first_rating_sets_first_review(client):
    uid = _uid()
    with get_db() as db:
        easy = memory.add(db, uid, "two-sum", "easy")
        hints = memory.add(db, uid, "3sum", "hints")
        hard = memory.add(db, uid, "coin-change", "struggled")
    t = xp.today()
    assert easy["due_on"] == (t + timedelta(days=3)).isoformat()
    assert hints["due_on"] == hard["due_on"] == (t + timedelta(days=1)).isoformat()


def test_boxes_move_up_stay_and_fall(client):
    uid = _uid()
    with get_db() as db:
        up = memory.add(db, uid, "two-sum", "easy")["id"]                  # box 1
        r = memory.apply_result(db, uid, up, "remembered", "write", DAY)
        assert (r["box_after"], r["due_on"]) == (2, (DAY + timedelta(days=7)).isoformat())
        r = memory.apply_result(db, uid, up, "partly", "write", DAY)
        assert (r["box_after"], r["due_on"]) == (2, (DAY + timedelta(days=7)).isoformat())
        for _ in range(5):
            r = memory.apply_result(db, uid, up, "remembered", "write", DAY)
        assert (r["box_after"], r["days"]) == (4, 30)                        # top box stays at 30 days
        r = memory.apply_result(db, uid, up, "forgot", "write", DAY)
        assert (r["box_after"], r["due_on"]) == (0, (DAY + timedelta(days=1)).isoformat())


def test_xp_once_per_problem_per_day_and_streak(client):
    uid = _uid()
    with get_db() as db:
        up = memory.add(db, uid, "two-sum", "easy")["id"]
        a = memory.apply_result(db, uid, up, "remembered", "write", DAY)
        b = memory.apply_result(db, uid, up, "remembered", "write", DAY)
        assert (a["xp_earned"], b["xp_earned"]) == (5, 0)
        assert db.execute("SELECT last_day FROM streaks WHERE user_id = ?", (uid,)).fetchone()["last_day"] == DAY.isoformat()


def test_daily_cap_oldest_first(client):
    uid = _uid()
    ids = ["two-sum", "3sum", "subsets", "climbing-stairs", "house-robber", "coin-change", "jump-game"]
    with get_db() as db:
        for i, pid in enumerate(ids):
            memory.add(db, uid, pid, "hints")
            db.execute("UPDATE user_problems SET due_on = ? WHERE problem_id = ?", ((DAY - timedelta(days=10 - i)).isoformat(), pid))
        t = memory.today_page(db, uid, DAY)
        assert [c["title"] for c in t["due"]][:2] == ["Two Sum", "3Sum"]          # oldest due first
        assert len(t["due"]) == 5 and t["waiting"] == 2 and t["minutes"] == 10
        memory.save_settings(db, uid, 3, None)
        assert len(memory.today_page(db, uid, DAY)["due"]) == 3
        # revising one today leaves cap - 1
        memory.apply_result(db, uid, t["due"][0]["id"], "remembered", "write", DAY)
        t2 = memory.today_page(db, uid, DAY)
        assert t2["done_today"] == 1 and len(t2["due"]) == 2


def test_bulk_tick_spreads_over_two_weeks(client):
    uid = _uid()
    with get_db() as db:
        all_ids = [r["id"] for r in db.execute("SELECT id FROM problems ORDER BY order_no")]
        r = memory.bulk_add(db, uid, all_ids + ["not-a-problem"], start=DAY)
        assert r["added"] == 50 and r["skipped"] == 1
        days = [row["due_on"] for row in db.execute("SELECT due_on FROM user_problems WHERE user_id = ?", (uid,))]
    assert min(days) == (DAY + timedelta(days=1)).isoformat() and max(days) <= (DAY + timedelta(days=14)).isoformat()
    per_day = {d: days.count(d) for d in set(days)}
    assert max(per_day.values()) <= 4                                           # no wall of 50 on one day
    assert r["xp_earned"] == memory.XP_ADD_DAY_MAX                               # bulk can't farm XP


def test_today_is_never_empty(client):
    uid = _uid()
    with get_db() as db:
        assert memory.today_page(db, uid, DAY)["bonus"] is None                  # nothing added yet: empty is fine
        memory.add(db, uid, "two-sum", "easy")
        memory.add(db, uid, "3sum", "hints")
        t = memory.today_page(db, uid, DAY)
    assert t["due"] == [] and t["bonus"]["title"] == "3Sum"                     # closest to being forgotten (lowest box)


def test_memory_status_and_dashboard(client):
    uid = _uid()
    with get_db() as db:
        a = memory.add(db, uid, "two-sum", "easy")["id"]
        b = memory.add(db, uid, "3sum", "hints")["id"]
        memory.add(db, uid, "subsets", "hints")
        memory.apply_result(db, uid, a, "remembered", "write", DAY)                # box 2, due later -> in memory
        memory.apply_result(db, uid, b, "forgot", "write", DAY)                    # box 0 after a fail -> forgotten
        d = memory.dashboard(db, uid, DAY)
    assert (d["in_memory"], d["fading"], d["forgotten"]) == (1, 1, 1)
    assert d["weak"][0]["pattern"] == "Sort + two pointers"
    assert d["week"]["revised"] == 2 and d["week"]["remembered_pct"] == 50


def test_recall_quiz_grading(client):
    uid = _uid()
    with get_db() as db:
        up = memory.add(db, uid, "two-sum", "easy")["id"]
        c = memory.mine(db, uid, up)
    q = memory.recall_quiz(c)
    assert "Complement lookup" in q["pattern_options"] and "complexity" not in q
    assert memory.grade_recall(c, "Complement lookup", "O(n)")["result"] == "remembered"
    assert memory.grade_recall(c, "Complement lookup", "O(n^2)")["result"] == "partly"
    assert memory.grade_recall(c, "Binary search", "O(n^2)")["result"] == "forgot"


# ---------- API ----------

def test_api_needs_login():
    with TestClient(app) as c:
        assert c.get("/api/today").status_code == 401
        assert c.get("/api/problems?search=two").status_code == 200       # browsing the list is open


def test_api_add_search_today_recall(client):
    s = client.get("/api/problems?search=two sum").json()
    assert s["problems"][0]["id"] == "two-sum" and not s["problems"][0]["added"]
    r = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "easy"}).json()
    assert r["xp_earned"] == 2
    assert client.post("/api/my/problems", json={"problem_id": "nope", "rating": "easy"}).status_code == 404
    assert client.get("/api/problems?search=two sum").json()["problems"][0]["added"]
    t = client.get("/api/today").json()
    assert t["bonus"]["title"] == "Two Sum" and t["reminder"]["title"] == "Do you still remember Two Sum?"
    one = client.get(f"/api/my/problems/{r['id']}").json()
    assert "key_points" not in one and "recall" not in one and one["has_recall"]  # no answers sent before the try
    q = client.get(f"/api/recall/{r['id']}").json()
    res = client.post(f"/api/recall/{r['id']}", json={"pattern": "Complement lookup", "complexity": "O(n)"}).json()
    assert q["title"] == "Two Sum" and res["result"] == "remembered" and res["box_after"] == 2 and res["xp_earned"] == 3


def test_api_write_mode_with_ai(client, monkeypatch):
    up = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "hints"}).json()["id"]
    monkeypatch.setattr(memory_router, "call_llm", lambda *a, **k: (
        {"result": "partly", "hit": [1, 3], "missed": [2, 4], "different_but_correct": False, "tip": "Check before you store."}, "fake"))
    r = client.post(f"/api/revise/{up}", json={"text": "use a dict of seen numbers, O(n)", "time_sec": 60}).json()
    assert r["result"] == "partly" and r["box_after"] == 0 and [k["hit"] for k in r["key_points"]] == [True, False, True, False]
    nb = client.get("/api/dsa/notebook").json()
    assert any(m["point"] == "look up target - x before storing x" for m in nb["missed"])   # Notebook shows the misses


def test_api_write_mode_without_ai_then_mark_yourself(client):
    up = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "easy"}).json()["id"]
    r = client.post(f"/api/revise/{up}", json={"text": "hash map of seen values"})
    assert r.status_code == 503 and "mark yourself" in r.json()["detail"]
    kp = client.get(f"/api/revise/{up}/key-points").json()
    assert len(kp["key_points"]) == 4
    s = client.post(f"/api/revise/{up}/self", json={"result": "remembered"}).json()
    assert s["box_after"] == 2 and s["xp_earned"] == 1                                 # self-marking: schedule moves, small XP
    blank = client.post(f"/api/revise/{up}", json={"text": "idk"}).json()             # too short: graded by code, no AI
    assert blank["result"] == "forgot"


def test_api_custom_problem_without_ai_uses_their_lines(client):
    r = client.post("/api/my/problems/custom", json={"title": "Odd Even List", "link": "https://leetcode.com/problems/odd-even-linked-list/",
                                                    "approach": "two pointers odd and even\nlink odd to even head at the end\nO(n) time O(1) space",
                                                    "rating": "hints"}).json()
    assert r["ai"] is False and r["card"]["key_points"][0] == "two pointers odd and even" and not r["card"]["checked"]
    mine = client.get("/api/my/problems").json()["problems"]
    assert mine[0]["custom"] and mine[0]["topic"] == "Other"                            # no topic picked
    assert client.get(f"/api/recall/{r['id']}").status_code == 400                     # no quiz options for custom ones
    bad = client.post("/api/my/problems/custom", json={"title": "X", "link": "javascript:alert(1)", "approach": "a long enough approach", "rating": "easy"})
    assert bad.status_code in (400, 422)


def test_custom_problem_topic_pick_and_change(client):
    body = {"title": "Implement Trie", "link": "https://leetcode.com/problems/implement-trie-prefix-tree/",
            "approach": "node with 26 children\nmark end of word\nO(L) per insert and search", "rating": "easy",
            "topic": "  Tries   and  Prefix "}
    r = client.post("/api/my/problems/custom", json=body).json()
    assert r["card"]["topic"] == "Tries and Prefix"                                    # cleaned: one line, single spaces
    ch = client.patch(f"/api/my/problems/{r['id']}/topic", json={"topic": "Dynamic Programming"})
    assert ch.status_code == 200 and ch.json()["topic"] == "Dynamic Programming"
    assert client.get("/api/my/problems").json()["problems"][0]["topic"] == "Dynamic Programming"
    listed = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "easy"}).json()
    assert client.patch(f"/api/my/problems/{listed['id']}/topic", json={"topic": "DP"}).status_code == 404   # our list keeps our topic
    assert client.patch("/api/my/problems/99999/topic", json={"topic": "DP"}).status_code == 404


def test_api_bulk_settings_report_delete(client):
    b = client.post("/api/my/problems/bulk", json={"problem_ids": ["two-sum", "3sum", "subsets"]}).json()
    assert b["added"] == 3
    assert client.put("/api/settings", json={"daily_cap": 8, "remind_hour": 21}).json() == {"daily_cap": 8, "remind_hour": 21}
    assert client.put("/api/settings", json={"daily_cap": 0}).status_code == 422
    assert client.post("/api/report/two-sum", json={"body": "Key point 3 looks wrong"}).json()["ok"]
    assert client.post("/api/report/nope", json={"body": "Key point 3 looks wrong"}).status_code == 404
    first = client.get("/api/my/problems").json()["problems"][0]["id"]
    assert client.delete(f"/api/my/problems/{first}").json()["ok"]
    assert len(client.get("/api/my/problems").json()["problems"]) == 2
    d = client.get("/api/dashboard").json()
    assert d["total"] == 2 and "weak" in d


def test_home_mission_sends_you_to_revise(client):
    up = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "hints"}).json()["id"]
    with get_db() as db:
        db.execute("UPDATE user_problems SET due_on = ? WHERE id = ?", (xp.today().isoformat(), up))
    t = client.get("/api/dsa/today").json()["tasks"][0]
    assert t["kind"] == "memory" and t["title"] == "Revise 1 problem" and "Two Sum" in t["why"]


# ---------- the same problem added twice ----------

def test_adding_a_list_problem_again_keeps_progress(client):
    first = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "easy"}).json()
    with get_db() as db:                                                       # they revised it up to box 3
        db.execute("UPDATE user_problems SET box = 3, due_on = '2026-12-30' WHERE id = ?", (first["id"],))
    again = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "struggled"}).json()
    assert again["already"] is True and again["id"] == first["id"] and again["xp_earned"] == 0
    mine = client.get("/api/my/problems").json()["problems"]
    assert len(mine) == 1 and mine[0]["box"] == 3 and mine[0]["due_on"] == "2026-12-30"   # nothing reset


def test_link_key_spots_the_same_link():
    k = memory.link_key
    assert k("https://www.LeetCode.com/problems/two-sum/description/?envType=x#a") == k("https://leetcode.com/problems/two-sum")
    assert k("http://leetcode.com/problems/two-sum/submissions/123/") == "leetcode.com/problems/two-sum"
    assert k("https://leetcode.com/problems/two-sum/") != k("https://leetcode.com/problems/3sum/")
    assert k("https://www.geeksforgeeks.org/problems/x/1/") == k("https://geeksforgeeks.org/problems/x/1")


def test_custom_same_link_twice_is_not_added_again(client):
    body = {"title": "Implement Trie", "link": "https://leetcode.com/problems/implement-trie-prefix-tree/",
            "approach": "node with 26 children\nmark end of word\nO(L) per insert and search", "rating": "easy"}
    first = client.post("/api/my/problems/custom", json=body).json()
    again = client.post("/api/my/problems/custom", json={**body, "link": "https://www.leetcode.com/problems/implement-trie-prefix-tree/description/"}).json()
    assert again["already"] is True and again["id"] == first["id"] and again["xp_earned"] == 0
    assert len(client.get("/api/my/problems").json()["problems"]) == 1


def test_custom_link_of_our_list_problem_points_to_the_list(client):
    body = {"title": "Two Sum", "link": "https://leetcode.com/problems/two-sum/description/",
            "approach": "hash map of value to index\ncheck complement first\nO(n) time", "rating": "easy"}
    r = client.post("/api/my/problems/custom", json=body).json()
    assert r.get("in_list") is True and r["problem_id"] == "two-sum"
    assert client.get("/api/my/problems").json()["problems"] == []                  # nothing added yet
    added = client.post("/api/my/problems", json={"problem_id": "two-sum", "rating": "easy"}).json()
    r2 = client.post("/api/my/problems/custom", json=body).json()                   # now it is already theirs
    assert r2["already"] is True and r2["id"] == added["id"]


def test_title_key_rules():
    k = memory.title_key
    assert k("1. Implement Trie (Prefix Tree)") == k("implement trie prefix tree") == "implement trie prefix tree"
    assert k("Two Sum") != k("Two Sum II")                                          # a different problem stays different
    assert k("Best Time to Buy & Sell Stock") == "best time to buy and sell stock"


def test_same_title_other_link_asks_first_then_student_decides(client):
    body = {"title": "Implement Trie", "link": "https://leetcode.com/problems/implement-trie-prefix-tree/",
            "approach": "node with 26 children\nmark end of word\nO(L) per insert and search", "rating": "easy"}
    first = client.post("/api/my/problems/custom", json=body).json()
    gfg = {**body, "title": "implement  trie!", "link": "https://www.geeksforgeeks.org/problems/trie-insert-and-search/1"}
    ask = client.post("/api/my/problems/custom", json=gfg).json()
    assert ask["by"] == "title" and ask["already"] is True and ask["id"] == first["id"]
    assert "leetcode.com" in ask["link"] and len(client.get("/api/my/problems").json()["problems"]) == 1   # not added yet
    new = client.post("/api/my/problems/custom", json={**gfg, "same_ok": True}).json()   # "No, it's different"
    assert new["id"] != first["id"] and len(client.get("/api/my/problems").json()["problems"]) == 2
    same_link = client.post("/api/my/problems/custom", json={**body, "same_ok": True}).json()
    assert same_link["by"] == "link" and same_link["already"] is True                # same_ok never beats the same link


def test_same_title_as_our_list_problem(client):
    body = {"title": "two sum", "link": "https://www.geeksforgeeks.org/problems/key-pair5616/1",
            "approach": "hash map of value to index\ncheck complement first\nO(n) time", "rating": "easy"}
    r = client.post("/api/my/problems/custom", json=body).json()
    assert r["by"] == "title" and r["in_list"] is True and r["problem_id"] == "two-sum"
    other = client.post("/api/my/problems/custom", json={**body, "title": "Two Sum II"}).json()
    assert "by" not in other and other["id"]                                         # 'II' = different, added straight away
