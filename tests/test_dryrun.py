"""Dry run tracer (web/static/dryrun_tracer.py). In the app it runs in the student's browser;
here we run the same file with normal Python to prove the recorded steps are right."""
import json
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "web" / "static" / "dryrun_tracer.py").read_text(encoding="utf-8")
ENV: dict = {}
exec(compile(SRC, "dryrun_tracer.py", "exec"), ENV)


def run(code, stdin="", max_steps=800):
    return json.loads(ENV["trace"](code, stdin, max_steps))


def test_steps_follow_the_lines_and_variables():
    r = run("a = [3, 1, 2]\ntotal = 0\nfor x in a:\n    total += x\nprint(total)\n")
    assert [s["l"] for s in r["steps"]] == [1, 2, 3, 4, 3, 4, 3, 4, 3, 5]
    assert r["out"] == "6\n" and r["error"] is None and r["calls"] == []
    last = r["steps"][-1]["v"]
    assert last["total"] == {"t": "val", "v": 6} and [c["v"] for c in last["a"]["v"]] == [3, 1, 2]
    assert r["steps"][-1]["o"] == 0                      # nothing printed yet when line 5 is ABOUT to run


def test_recursion_builds_a_call_tree_with_return_values():
    r = run("def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\nprint(fib(3))\n")
    calls = r["calls"]
    assert [(c["a"], c["d"], c["p"], c["r"]) for c in calls] == [
        ("n=3", 1, 0, "2"), ("n=2", 2, 1, "1"), ("n=1", 3, 2, "1"), ("n=0", 3, 2, "0"), ("n=1", 2, 1, "1")]
    assert all(c["s"] < c["e"] for c in calls) and r["out"] == "2\n"
    kinds = [s["e"] for s in r["steps"]]
    assert kinds.count("call") == 5 and kinds.count("return") == 5
    ret = next(s for s in r["steps"] if s["e"] == "return")
    assert ret["r"] == {"t": "val", "v": 1} and ret["c"] == 3 and ret["v"]["n"]["v"] == 1


def test_backtracking_shows_the_path_growing_and_shrinking():
    code = ("res = []\ndef go(start, path):\n    if len(path) == 2:\n        res.append(path[:])\n        return\n"
            "    for i in range(start, 3):\n        path.append(i)\n        go(i + 1, path)\n        path.pop()\ngo(0, [])\nprint(res)\n")
    r = run(code)
    assert r["out"] == "[[0, 1], [0, 2], [1, 2]]\n" and len(r["calls"]) == 7
    sizes = [len(s["v"]["path"]["v"]) for s in r["steps"] if "path" in s["v"]]
    assert max(sizes) == 2 and sizes[-1] == 0                 # it grows, then every choice is undone
    inside = next(s for s in r["steps"] if s["c"] != 0)
    assert "res" in inside["g"] and "go" not in inside["g"]   # outside values are shown, functions are not


def test_input_grid_and_other_types():
    r = run("n = int(input())\ng = [[0] * n for _ in range(n)]\ng[1][0] = 7\nd = {'a': 1}\ns = {2, 1}\nt = (1, 'x')\n", "2\n")
    v = r["steps"][-1]["v"]
    assert v["n"]["v"] == 2 and v["g"]["t"] == "list" and v["g"]["v"][1]["v"][0]["v"] == 7
    assert v["d"] == {"t": "dict", "v": [[{"t": "str", "v": "a", "more": False}, {"t": "val", "v": 1}]], "n": 1}
    assert [x["v"] for x in v["s"]["v"]] == [1, 2]
    assert r["error"] is None


def test_errors_point_at_the_line():
    r = run("a = [1, 2]\ni = 5\nprint(a[i])\n")
    assert r["error"]["type"] == "IndexError" and r["error"]["line"] == 3 and r["steps"][-1]["e"] == "error"
    assert run("x = (1\n")["error"]["type"] == "SyntaxError"
    assert "Input box" in run("n = int(input())\n")["error"]["msg"]
    deep = run("def f(n):\n    return f(n + 1)\nf(0)\n", max_steps=100000)
    assert deep["error"]["type"] == "RecursionError" and "base case" in deep["error"]["msg"]


def test_infinite_loop_is_cut_and_stdout_is_given_back():
    import sys
    before = sys.stdout
    r = run("i = 0\nwhile True:\n    i += 1\n", max_steps=50)
    assert r["cut"] is True and len(r["steps"]) == 50 and r["error"] is None
    assert sys.stdout is before and sys.gettrace() is None
