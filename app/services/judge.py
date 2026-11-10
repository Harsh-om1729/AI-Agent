"""Run a student's Python code on many tests in ONE Judge0 run (saves the free quota).

How: we wrap the student's code in a small harness that feeds each test input on stdin,
captures what it prints, and prints one marked line per test. Judge0 runs the harness;
we compare each captured output with the proven answer here.
Student code still runs ONLY inside Judge0, never on our server.
"""
import base64
import json
import secrets

from app.services import code_runner, verify

HARNESS = r'''
import base64, io, json, sys
_SRC = base64.b64decode("{src}").decode()
_TESTS = json.loads(base64.b64decode("{tests}").decode())
_REAL_OUT = sys.stdout
for _i, _inp in enumerate(_TESTS):
    sys.stdin = io.TextIOWrapper(io.BytesIO(_inp.encode()), encoding="utf-8")
    _buf = io.StringIO()
    sys.stdout = _buf
    _err = ""
    try:
        exec(compile(_SRC, "solution.py", "exec"), {{"__name__": "__main__"}})
    except SystemExit:
        pass
    except BaseException as _e:
        _err = type(_e).__name__ + ": " + str(_e)
    finally:
        sys.stdout = _REAL_OUT
    _REAL_OUT.write("{mark}" + json.dumps({{"i": _i, "out": _buf.getvalue()[:20000], "err": _err[:300]}}) + "\n")
'''


def build_harness(code: str, inputs: list[str], mark: str) -> str:
    return HARNESS.format(
        src=base64.b64encode(code.encode()).decode(),
        tests=base64.b64encode(json.dumps(inputs).encode()).decode(),
        mark=mark,
    )


def parse(stdout: str, mark: str, n: int) -> list[dict | None]:
    """One result per test (None if the run stopped before reaching it)."""
    results: list[dict | None] = [None] * n
    for line in stdout.splitlines():
        if line.startswith(mark):
            try:
                r = json.loads(line[len(mark):])
            except json.JSONDecodeError:
                continue
            if isinstance(r, dict) and isinstance(r.get("i"), int) and 0 <= r["i"] < n:
                results[r["i"]] = r
    return results


def grade(code: str, tests: list[dict], send=None, time_limit: int = 5) -> dict:
    """tests = [{"input", "output"}]. Returns per-test pass/fail and a summary."""
    mark = "@@T" + secrets.token_hex(6) + "@@"
    run = code_runner.run_code("python", build_harness(code, [t["input"] for t in tests], mark),
                               send=send, cpu_time_limit=time_limit)
    raw = parse(run["stdout"], mark, len(tests))
    rows = []
    for t, r in zip(tests, raw):
        if r is None:
            rows.append({"pass": False, "got": "", "error": "Didn't finish (too slow or crashed earlier)"})
        elif r["err"]:
            rows.append({"pass": False, "got": r["out"], "error": r["err"]})
        else:
            rows.append({"pass": verify.same(r["out"], t["output"]), "got": r["out"], "error": ""})
    passed = sum(r["pass"] for r in rows)
    status = "Accepted" if passed == len(tests) else ("Too slow" if run["status"].startswith("Too slow") else "Wrong answer")
    if run["compile_output"] or (not any(raw) and run["stderr"]):
        status = "Error"
    return {"status": status, "passed": passed, "total": len(tests), "rows": rows,
            "time": run.get("time"), "stderr": (run["stderr"] or run["compile_output"])[-800:]}
