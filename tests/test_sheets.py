"""Sheet Tracker: our sheet, My Sheet from pasted LeetCode links, ticks with XP, notes."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import xp
from app.services import sheets

SIGNUP = {"name": "Ravi", "email": "ravi@example.com", "password": "secret123"}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_parse_leetcode_links():
    assert sheets.parse_leetcode("https://leetcode.com/problems/two-sum/description/") == \
        ("https://leetcode.com/problems/two-sum/", "Two Sum")
    assert sheets.parse_leetcode("https://www.leetcode.com/problems/3sum") == ("https://leetcode.com/problems/3sum/", "3sum")
    assert sheets.parse_leetcode("https://leetcode.com/problems/lru-cache/?envType=study-plan")[1] == "Lru Cache"
    for bad in ("https://evil.com/problems/two-sum/", "https://leetcode.com/contest/", "ftp://leetcode.com/problems/x/",
                "https://leetcode.com.evil.com/problems/two-sum/"):
        assert sheets.parse_leetcode(bad) is None


def test_our_sheet_browsable_without_login(client):
    s = client.get("/api/dsa/sheets/ours").json()
    assert s["total"] == len(sheets.our_items()) > 0 and s["done"] == 0
    first = s["topics"][0]["items"][0]
    assert first["status"] == "todo" and first["url"].startswith("https://leetcode.com/problems/")
    assert client.get("/api/dsa/sheets/mine").status_code == 401
    assert client.post("/api/dsa/progress", json={"key": first["key"], "status": "done"}).status_code == 401
    assert client.get("/api/dsa/sheets/nope").status_code == 404


def test_tick_gives_xp_once_and_saves_notes(client):
    client.post("/api/auth/signup", json=SIGNUP)
    key = client.get("/api/dsa/sheets/ours").json()["topics"][0]["items"][0]["key"]
    r = client.post("/api/dsa/progress", json={"key": key, "status": "done"}).json()
    assert r["xp_earned"] == sheets.XP_TICK and r["streak_grew"] and r["progress"]["xp"] == sheets.XP_TICK
    client.post("/api/dsa/progress", json={"key": key, "status": "todo"})
    assert client.post("/api/dsa/progress", json={"key": key, "status": "done"}).json()["xp_earned"] == 0  # no farming
    r = client.post("/api/dsa/progress", json={"key": key, "note": "use a count map"}).json()
    assert r["status"] == "done" and r["note"] == "use a count map"          # note alone keeps the status
    s = client.get("/api/dsa/sheets/ours").json()
    item = s["topics"][0]["items"][0]
    assert item["status"] == "done" and item["note"] == "use a count map" and s["done"] == 1
    assert client.post("/api/dsa/progress", json={"key": key, "status": "maybe"}).status_code == 400
    assert client.post("/api/dsa/progress", json={"key": "q:not-real", "status": "done"}).status_code == 404


def test_daily_xp_cap(client):
    client.post("/api/auth/signup", json=SIGNUP)
    keys = [i["key"] for i in sheets.our_items()][: sheets.XP_TICKS_PER_DAY + 2]
    got = [client.post("/api/dsa/progress", json={"key": k, "status": "done"}).json() for k in keys]
    assert sum(r["xp_earned"] for r in got) == sheets.XP_TICK * sheets.XP_TICKS_PER_DAY
    assert got[-1]["capped"] and got[-1]["status"] == "done"                 # still saved, just no XP


def test_my_sheet_from_pasted_links(client):
    client.post("/api/auth/signup", json=SIGNUP)
    text = ("https://leetcode.com/problems/two-sum/\nhttps://leetcode.com/problems/two-sum/description/ "
            "https://leetcode.com/problems/valid-parentheses/ https://example.com/x")
    r = client.post("/api/dsa/sheets/mine", json={"links": text, "topic": "Stack", "difficulty": "Easy"}).json()
    assert r == {"added": 2, "already_there": 1, "not_supported": 1, "full": False}
    again = client.post("/api/dsa/sheets/mine", json={"links": "https://leetcode.com/problems/two-sum", "topic": "Stack"}).json()
    assert again["added"] == 0 and again["already_there"] == 1
    assert client.post("/api/dsa/sheets/mine", json={"links": "no links here", "topic": "Stack"}).status_code == 400
    assert client.post("/api/dsa/sheets/mine", json={"links": text, "topic": "Stack", "difficulty": "Super"}).status_code == 400

    s = client.get("/api/dsa/sheets/mine").json()
    assert s["total"] == 2 and [i["title"] for i in s["topics"][0]["items"]] == ["Two Sum", "Valid Parentheses"]
    item = s["topics"][0]["items"][0]
    assert client.post("/api/dsa/progress", json={"key": item["key"], "status": "revise"}).json()["status"] == "revise"
    assert client.get("/api/dsa/sheets/mine").json()["revise"] == 1

    # another student can't tick or delete my items
    client.post("/api/auth/logout")
    client.post("/api/auth/signup", json={**SIGNUP, "email": "other@example.com"})
    assert client.post("/api/dsa/progress", json={"key": item["key"], "status": "done"}).status_code == 404
    assert client.delete(f"/api/dsa/sheets/mine/{item['id']}").status_code == 404
    assert client.get("/api/dsa/sheets/mine").json()["total"] == 0


def test_remove_from_my_sheet(client):
    client.post("/api/auth/signup", json=SIGNUP)
    client.post("/api/dsa/sheets/mine", json={"links": "https://leetcode.com/problems/two-sum/", "topic": "Other"})
    item = client.get("/api/dsa/sheets/mine").json()["topics"][0]["items"][0]
    assert client.delete(f"/api/dsa/sheets/mine/{item['id']}").json() == {"ok": True}
    assert client.get("/api/dsa/sheets/mine").json()["total"] == 0


def test_links_from_other_sites_make_titles_without_fetching():
    ok = {
        "https://www.geeksforgeeks.org/problems/key-pair5616/1": ("https://www.geeksforgeeks.org/problems/key-pair5616/1/", "Key Pair"),
        "https://practice.geeksforgeeks.org/problems/two-sum-1587115620/1?page=1": ("https://practice.geeksforgeeks.org/problems/two-sum-1587115620/1/", "Two Sum"),
        "https://takeuforward.org/data-structure/kadanes-algorithm-maximum-subarray-sum-in-an-array/":
            ("https://takeuforward.org/data-structure/kadanes-algorithm-maximum-subarray-sum-in-an-array/", "Kadanes Algorithm Maximum Subarray Sum In An Array"),
        "https://takeuforward.org/plus/dsa/problems/two-sum": ("https://takeuforward.org/plus/dsa/problems/two-sum/", "Two Sum"),
        "https://codeforces.com/problemset/problem/1520/d": ("https://codeforces.com/problemset/problem/1520/D", "Codeforces 1520D"),
        "https://codeforces.com/contest/4/problem/A": ("https://codeforces.com/problemset/problem/4/A", "Codeforces 4A"),
        "https://www.codechef.com/problems/flow001": ("https://www.codechef.com/problems/flow001/", "CodeChef FLOW001"),
        "https://www.hackerrank.com/challenges/2d-array/problem": ("https://www.hackerrank.com/challenges/2d-array/", "2d Array"),
        "https://www.interviewbit.com/problems/max-sum-contiguous-subarray/": ("https://www.interviewbit.com/problems/max-sum-contiguous-subarray/", "Max Sum Contiguous Subarray"),
        "https://www.naukri.com/code360/problems/two-sum_839653": ("https://www.naukri.com/code360/problems/two-sum_839653/", "Two Sum"),
        "https://leetcode.com/problems/two-sum/": ("https://leetcode.com/problems/two-sum/", "Two Sum"),
    }
    for link, want in ok.items():
        assert sheets.parse_link(link) == want, link
    for bad in ("https://takeuforward.org/", "https://takeuforward.org/dsa", "https://www.geeksforgeeks.org/courses",
                "https://codeforces.com/blog/entry/1", "https://geeksforgeeks.org.evil.com/problems/x/1",
                "https://evil.com/problems/two-sum/", "javascript:alert(1)", "https://www.geeksforgeeks.org/problems/<script>/1"):
        assert sheets.parse_link(bad) is None, bad
    assert sheets.site_name("https://takeuforward.org/data-structure/x/") == "Striver (takeUforward)"
    assert sheets.site_name("https://leetcode.com/problems/x/") == "LeetCode"


def test_my_sheet_accepts_gfg_and_striver_links(client):
    client.post("/api/auth/signup", json=SIGNUP)
    text = ("https://www.geeksforgeeks.org/problems/key-pair5616/1 "
            "https://takeuforward.org/data-structure/kadanes-algorithm-maximum-subarray-sum-in-an-array/ https://example.com/x")
    r = client.post("/api/dsa/sheets/mine", json={"links": text, "topic": "Arrays & Hashing"}).json()
    assert r == {"added": 2, "already_there": 0, "not_supported": 1, "full": False}
    titles = {i["title"] for t in client.get("/api/dsa/sheets/mine").json()["topics"] for i in t["items"]}
    assert titles == {"Key Pair", "Kadanes Algorithm Maximum Subarray Sum In An Array"}


def test_week_chart_counts_ticks_per_day(client):
    client.post("/api/auth/signup", json=SIGNUP)
    week = client.get("/api/dsa/sheets/ours").json()["week"]
    assert len(week) == 7 and sum(d["done"] for d in week) == 0 and week[-1]["day"] == xp.today().isoformat()
    first = client.get("/api/dsa/sheets/ours").json()["topics"][0]["items"]
    client.post("/api/dsa/progress", json={"key": first[0]["key"], "status": "done"})
    client.post("/api/dsa/progress", json={"key": first[1]["key"], "status": "revise"})     # revise is not "done"
    assert client.get("/api/dsa/sheets/ours").json()["week"][-1]["done"] == 1
    client.post("/api/dsa/sheets/mine", json={"links": "https://leetcode.com/problems/two-sum/", "topic": "Other"})
    mine = client.get("/api/dsa/sheets/mine").json()
    client.post("/api/dsa/progress", json={"key": mine["topics"][0]["items"][0]["key"], "status": "done"})
    assert client.get("/api/dsa/sheets/mine").json()["week"][-1]["done"] == 1
    assert client.get("/api/dsa/sheets/ours").json()["week"][-1]["done"] == 1                # sheets are counted apart
