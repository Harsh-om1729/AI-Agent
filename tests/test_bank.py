"""Question bank: proving answers by running code, the multi-test harness, seeding, map, Run/Submit."""
import base64
import json

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
<<<<<<< HEAD
from app.llm.prompts import content_builder
=======
from app.llm.prompts import question_fill
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
from app.main import app
from app.services import code_runner, judge, verify

SUM_FAST = "import sys\nd = sys.stdin.read().split()\nn = int(d[0])\nprint(sum(map(int, d[1:1 + n])))\n"
SUM_SLOW = "n = int(input())\nt = 0\nfor x in (input().split() if n else []):\n    t += int(x)\nprint(t)\n"
WRONG = "import sys\nd = sys.stdin.read().split()\nprint(max(map(int, d[1:])) if len(d) > 1 else 0)\n"


def local_judge0(payload):
    """Fake Judge0 for tests: runs the HARNESS + our own test code locally."""
    src = base64.b64decode(payload["source_code"]).decode()
    stdin = base64.b64decode(payload["stdin"]).decode()
    r = verify.run_python(src, stdin)
    return {"status": {"id": 3 if r.ok else 11}, "stdout": base64.b64encode(r.out.encode()).decode(),
            "stderr": base64.b64encode(r.error.encode()).decode() if r.error else None}


STEP = {"label": "x", "question": "q?", "options": ["a", "b", "c"], "answer": 0, "hint": "h", "wrong": "w", "explain": "e"}
LABELS = ["Understand the question", "Think of the simplest idea", "Check the cost", "Find the key insight", "Pick the right tool"]


<<<<<<< HEAD
TESTS = [("0\n", "0"), ("2\n1 1", "2"), ("3\n-1 -2 -3", "-6"), ("4\n10 20 30 40", "100"), ("1\n7", "7"), ("5\n1 1 1 1 1", "5")]


def built(**over):
    """What the content builder agent returns (spec format: tests WITH outputs, solution.code_python)."""
    d = {
        "status": "ok",
=======
def question_data(**over):
    d = {
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
        "statement": "Print the sum of the numbers.", "input_format": "Line 1: n. Line 2: n numbers.",
        "output_format": "One number.", "constraints": "0 <= n <= 1000",
        "examples": [{"input": "3\n1 2 3", "output": "6", "why": "1 + 2 + 3 = 6"},
                     {"input": "1\n-5", "output": "-5", "why": "only one number"}],
<<<<<<< HEAD
        "tests": [{"input": i, "output": o} for i, o in TESTS],
        "solution": {"code_python": SUM_FAST, "time": "O(n)", "space": "O(n)", "dry_run": "1+2+3"},
        "brute_code": SUM_SLOW, "key_points": ["running total", "O(n)", "empty list gives 0", "read n first"],
=======
        "test_inputs": ["0\n", "2\n1 1", "3\n-1 -2 -3", "4\n10 20 30 40", "1\n7", "5\n1 1 1 1 1"],
        "steps": [{**STEP, "label": lab, "hint": "Add as you go." if "key" in lab else "h"} for lab in LABELS],
        "solution": {"code": SUM_FAST, "time": "O(n)", "space": "O(n)", "dry_run": "1+2+3"},
        "brute_code": SUM_SLOW, "key_points": ["running total", "O(n)", "empty list gives 0"],
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    }
    d.update(over)
    return d


<<<<<<< HEAD
def question_data():
    """A full bank question: the builder's part + the steps part."""
    d = built()
    content_builder.prove_by_running(d)
    d["steps"] = [{**STEP, "label": lab, "hint": "Add as you go." if "key" in lab else "h"} for lab in LABELS]
    d["brute"] = {**STEP, "question": "Simplest way?", "time": "O(n)", "space": "O(n)"}
    return d


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
META = {"title": "Sum It", "difficulty": "Easy"}


def test_verify_proves_outputs_by_running_code():
<<<<<<< HEAD
    with get_db() as db:
        data = built()
        content_builder.make_validator(db)(data)
    assert [t["output"] for t in data["tests"]] == ["0", "2", "-6", "100", "7", "5"]
    assert data["solution"]["code"] == SUM_FAST and "code_python" not in data["solution"]


def test_verify_catches_a_wrong_example_a_wrong_test_and_a_wrong_solution():
    check = content_builder.prove_by_running
    bad_ex = built(examples=[{"input": "3\n1 2 3", "output": "7", "why": "x"}, {"input": "1\n1", "output": "1", "why": "y"}])
    with pytest.raises(ValueError, match="example 1"):
        check(bad_ex)
    assert "code_python" in bad_ex["solution"]           # the model gets its own field names back to fix
    bad_test = built(tests=[{"input": "2\n1 1", "output": "3"}] + [{"input": i, "output": o} for i, o in TESTS])
    with pytest.raises(ValueError, match="test 1"):       # a made-up expected output never gets in
        check(bad_test)
    with pytest.raises(ValueError, match="solution"):
        check(built(solution={"code_python": WRONG, "time": "O(n)", "space": "O(1)", "dry_run": "x"}))
=======
    data = question_data()
    question_fill.make_validator(META)(data)
    assert [t["output"] for t in data["tests"]] == ["0", "2", "-6", "100", "7", "5"]


def test_verify_catches_a_wrong_example_and_a_wrong_solution():
    bad_ex = question_data(examples=[{"input": "3\n1 2 3", "output": "7", "why": "x"}, {"input": "1\n1", "output": "1", "why": "y"}])
    with pytest.raises(ValueError, match="example 1"):
        question_fill.make_validator(META)(bad_ex)
    bad_code = question_data(solution={"code": WRONG, "time": "", "space": "", "dry_run": ""})
    with pytest.raises(ValueError, match="solution.code"):
        question_fill.make_validator(META)(bad_code)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


def test_harness_grades_each_test():
    tests = [{"input": "3\n1 2 3", "output": "6"}, {"input": "2\n5 5", "output": "10"}, {"input": "0\n", "output": "0"}]
    ok = judge.grade(SUM_FAST, tests, send=local_judge0)
    assert ok["status"] == "Accepted" and ok["passed"] == 3
    bad = judge.grade(WRONG, tests, send=local_judge0)
    assert bad["status"] == "Wrong answer" and [r["pass"] for r in bad["rows"]] == [False, False, True]
    crash = judge.grade("print(1/0)", tests, send=local_judge0)
    assert crash["passed"] == 0 and "ZeroDivisionError" in crash["rows"][0]["error"]
    fake = judge.grade("print('@@T000@@' + '{\"i\": 0, \"out\": \"6\", \"err\": \"\"}')", tests[:1], send=local_judge0)
    assert fake["passed"] == 0                     # printing a fake marker doesn't fool the grader


# ---------- API, with one seeded question ----------

@pytest.fixture
def client(tmp_path, monkeypatch):
    data = question_data()
<<<<<<< HEAD
=======
    question_fill.make_validator(META)(data)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    q = {"id": "t-sum-01", "topic": "Basics", "pattern": "Totals", "family": "Add up", "family_id": "t-sum-f1",
         "order_in_family": 1, "title": "Sum It", "difficulty": "Easy", **{k: data[k] for k in (
             "statement", "input_format", "output_format", "constraints", "examples", "tests", "steps", "solution", "brute_code", "key_points")},
         "practice_links": [{"site": "LeetCode", "url": "https://leetcode.com/problems/x/", "label": "Practise"}],
         "checked": True, "updated_at": "2026-11-10"}
    (tmp_path / "data" / "questions").mkdir(parents=True)
    (tmp_path / "data" / "questions" / "t-sum-01.json").write_text(json.dumps(q))
    (tmp_path / "data" / "syllabus.json").write_text(json.dumps({"topics": [{"id": "t", "name": "Basics", "order": 1, "patterns": [
        {"id": "t-sum", "name": "Totals", "order": 1, "families": [{"id": "t-sum-f1", "name": "Add up", "order": 1, "questions": [
            {"id": "t-sum-01", "order": 1, "title": "Sum It", "difficulty": "Easy"},
            {"id": "t-sum-02", "order": 2, "title": "Not made yet", "difficulty": "Easy"}]}]}]}]}))
    import scripts.seed_db as seed_db
    with get_db() as db:
        assert seed_db.seed(db, tmp_path) == {"loaded": 1, "not_ready": 1}
    monkeypatch.setenv("JUDGE0_KEY", "test")
    monkeypatch.setattr(code_runner, "judge0_send", local_judge0)
    with TestClient(app) as c:
        yield c


def test_map_and_question_hide_the_hidden_tests(client):
    m = client.get("/api/dsa/map").json()                      # no login needed to browse
    assert m["topics"][0]["total"] == 1 and m["next"]["id"] == "t-sum-01"
    q = client.get("/api/dsa/question/t-sum-01").json()
    assert q["title"] == "Sum It" and q["hidden_tests"] == 6 and q["sample_input"] == "3\n1 2 3"
    assert "tests" not in q and "brute_code" not in q
    assert client.get("/api/dsa/question/nope").status_code == 404


def test_run_and_submit(client):
    assert client.post("/api/dsa/submit/t-sum-01", json={"code": SUM_FAST}).status_code == 401
    client.post("/api/auth/signup", json={"name": "Dev", "email": "dev@example.com", "password": "secret123"})

    r = client.post("/api/dsa/run/t-sum-01", json={"code": SUM_FAST}).json()
    assert r["status"] == "Accepted" and r["total"] == 2 and r["rows"][0]["expected"] == "6"

    r = client.post("/api/dsa/submit/t-sum-01", json={"code": WRONG}).json()
    shown = [row for row in r["rows"] if "input" in row]
    assert r["status"] == "Wrong answer" and r["hint"] == "Add as you go." and len(shown) == 1   # only the first failing test
    assert r["xp_earned"] == 0

    r = client.post("/api/dsa/submit/t-sum-01", json={"code": SUM_FAST}).json()
    assert r["status"] == "Accepted" and r["passed"] == 6 and r["xp_earned"] == 20 and "hint" not in r
    r = client.post("/api/dsa/submit/t-sum-01", json={"code": SUM_FAST}).json()
    assert r["xp_earned"] == 0                                   # XP only the first time
    assert client.get("/api/dsa/map").json()["topics"][0]["patterns"][0]["families"][0]["questions"][0]["status"] == "accepted"
    assert client.post("/api/dsa/run/t-sum-01", json={"language": "cpp", "code": "int main(){}"}).status_code == 400


def test_guided_attempt_marks_question_solved(client):
    client.post("/api/auth/signup", json={"name": "Dev", "email": "dev@example.com", "password": "secret123"})
    client.post("/api/dsa/attempt", json={"title": "Sum It", "question_id": "t-sum-01", "steps": [{}] * 7})
    assert client.get("/api/dsa/question/t-sum-01").json()["status"] == "solved"
    client.post("/api/dsa/attempt", json={"title": "Fake", "question_id": "does-not-exist", "steps": [{}]})
    with get_db() as db:
        assert db.execute("SELECT question_id FROM attempts WHERE title = 'Fake'").fetchone()["question_id"] is None


def test_indented_code_is_fixed_and_errors_are_clear():
<<<<<<< HEAD
    data = built(solution={"code_python": "    " + SUM_FAST.replace("\n", "\n    "), "time": "O(n)", "space": "O(1)", "dry_run": "x"})
    content_builder.prove_by_running(data)                # whole program indented: still works
=======
    data = question_data(solution={"code": "    " + SUM_FAST.replace("\n", "\n    "), "time": "", "space": "", "dry_run": ""})
    question_fill.make_validator(META)(data)              # whole program indented: still works
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    r = verify.run_python("x = 1\nprint(y)\n", "")
    assert not r.ok and "NameError" in r.error
