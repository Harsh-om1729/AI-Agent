"""Agent `content_builder` (content_builder.txt): one syllabus idea -> a solved, tested question.

Replaces the old one-shot `question_fill`. The model works in a loop with 3 tools:
  search_bank(text)          - is this question already in our bank? (stop as duplicate)
  run_tests(code, tests)     - run its solution on its tests, on the owner's laptop (offline pipeline only)
  check_simplicity(texts)    - flags long lines, long sentences and hard words
Max 8 model turns. After 3 failed test runs the tool tells it to stop: status "needs_human".

Then validate() PROVES the final answer by running code (never trusting the model):
every example and test must print the expected output with BOTH solution and brute_code.
Students never wait for this: it runs only in scripts/pregenerate.py.
"""
import json
import re
import sqlite3
import textwrap

from app.llm import prompts
from app.llm.client import Tool
from app.services import verify

NAME = "content_builder"
MAX_STEPS = 8
MAX_FAILED_RUNS = 3
TEMPERATURE = 0.5
STATUSES = ("ok", "duplicate", "needs_human")

# Words a tired student at 11 pm should not meet (with the simple word to use instead).
HARD_WORDS = {
    "utilize": "use", "utilise": "use", "subsequently": "then", "respectively": "in order", "aforementioned": "this",
    "thereby": "so", "furthermore": "also", "consequently": "so", "henceforth": "from now on", "whereas": "but",
    "ascertain": "find out", "commence": "start", "terminate": "stop", "facilitate": "help", "aggregate": "total",
    "contiguous": "next to each other", "lexicographically": "in dictionary order", "monotonically": "always",
    "arbitrary": "any", "denote": "mean", "pertaining": "about", "nonetheless": "still",
}
TECH_OK = {"lexicographical", "implementation", "subsequence", "subarrays", "subarray", "complexity", "dictionary",
           "frequencies", "frequency", "characters", "parentheses", "palindrome", "palindromes", "permutation",
           "permutations", "combinations", "backtracking", "occurrences", "intervals", "increasing", "decreasing"}


def prompt(meta: dict, earlier_titles: list[str], fix_notes: list[str] | None = None) -> str:
    notes = ""
    if fix_notes:
        notes = "\nA REVIEWER FOUND THESE PROBLEMS IN YOUR LAST VERSION. FIX THEM:\n- " + "\n- ".join(fix_notes) + "\n"
    return prompts.build(
        NAME, title=meta["title"], idea=meta["idea"], topic=meta["topic"], pattern=meta["pattern"],
        family=meta["family"], difficulty=meta["difficulty"], order_in_family=meta["order_in_family"],
        earlier_titles=", ".join(earlier_titles) or "none (this is the first)", fix_notes=notes,
    )


# ---------- the tools ----------

def check_simplicity(texts: list[str]) -> dict:
    """Plain Python, no AI: flags anything a tired student would struggle with."""
    if isinstance(texts, str):
        texts = [texts]
    flags = []
    for n, text in enumerate(texts):
        text = str(text)
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if len(lines) > 4 or len(text) > 400:
            flags.append(f"text {n}: too long ({len(lines)} lines, {len(text)} characters). Max 3-4 short lines.")
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            words = sentence.split()
            if len(words) > 24:
                flags.append(f"text {n}: a sentence has {len(words)} words. Split it: \"{' '.join(words[:8])} ...\"")
        for word in re.findall(r"[A-Za-z]+", text):
            w = word.lower()
            if w in HARD_WORDS:
                flags.append(f"text {n}: hard word \"{word}\". Say \"{HARD_WORDS[w]}\".")
            elif len(w) > 14 and w not in TECH_OK:
                flags.append(f"text {n}: long word \"{word}\". Is there a simpler one?")
    return {"ok": not flags, "flags": flags[:12]}


def make_tools(db: sqlite3.Connection, search_fn=None) -> list[Tool]:
    """The 3 tools, bound to our database. search_fn(db, text) -> chunks (tests pass a fake)."""
    state = {"failed_runs": 0}

    def _search(fn, db, text):
        """Only guided questions count as duplicates (the revision list is a different thing)."""
        try:
            return fn(db, text, k=6, source="questions")
        except TypeError:          # a test fake without `source`
            return [h for h in fn(db, text, k=6) if h.get("question_id")]

    def search_bank(text: str) -> dict:
        hits = []
        try:
            from app.rag.search import search
            for h in _search(search_fn or search, db, str(text)):
                if h["question_id"] not in [x["id"] for x in hits]:
                    hits.append({"id": h["question_id"], "score": h["score"]})
        except RuntimeError:          # no embedding model: fall back to matching words in titles
            words = set(re.findall(r"[a-z]+", str(text).lower()))
            for r in db.execute("SELECT id, title FROM questions"):
                overlap = len(words & set(re.findall(r"[a-z]+", r["title"].lower())))
                if overlap:
                    hits.append({"id": r["id"], "score": overlap})
            hits.sort(key=lambda h: -h["score"])
        out = []
        for h in hits[:3]:
            row = db.execute("SELECT title, data_json FROM questions WHERE id = ?", (h["id"],)).fetchone()
            if row:
                q = json.loads(row["data_json"])
                out.append({"id": h["id"], "title": row["title"], "statement": q.get("statement", ""),
                            "input_format": q.get("input_format", ""), "score": h["score"]})
        return {"results": out}

    def run_tests(code: str, tests: list) -> dict:
        if state["failed_runs"] >= MAX_FAILED_RUNS:
            return {"stop": True, "message": f"{MAX_FAILED_RUNS} test runs already failed. Stop now and return "
                                             "status \"needs_human\" with notes_for_human saying what is unclear."}
        code = textwrap.dedent(str(code)).strip("\n") + "\n"
        failed, passed = [], 0
        for n, t in enumerate(tests if isinstance(tests, list) else []):
            inp, want = str(t.get("input", "")) if isinstance(t, dict) else "", str(t.get("output", "")) if isinstance(t, dict) else ""
            got = verify.run_python(code, inp)
            if got.ok and verify.same(got.out, want):
                passed += 1
            else:
                failed.append({"test": n, "input": inp[:300], "expected": want[:200], "got": got.out.strip()[:200], "error": got.error[:300]})
        if failed:
            state["failed_runs"] += 1
        return {"passed": passed, "total": len(tests) if isinstance(tests, list) else 0, "failed": failed[:3],
                "failed_runs_so_far": state["failed_runs"], "max_failed_runs": MAX_FAILED_RUNS}

    str_list = {"type": "array", "items": {"type": "string"}}
    test_list = {"type": "array", "items": {"type": "object", "properties": {"input": {"type": "string"}, "output": {"type": "string"}},
                                            "required": ["input", "output"]}}
    return [
        Tool("search_bank", "Find questions already in our bank that look like this one.",
             {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}, search_bank),
        Tool("run_tests", "Run a full Python 3 program (reads stdin) on tests and report which ones fail.",
             {"type": "object", "properties": {"code": {"type": "string"}, "tests": test_list}, "required": ["code", "tests"]}, run_tests),
        Tool("check_simplicity", "Flag text that is too long or uses hard words.",
             {"type": "object", "properties": {"texts": str_list}, "required": ["texts"]}, check_simplicity),
    ]


# ---------- checking the final answer ----------

def make_validator(db: sqlite3.Connection):
    def validate(data: dict) -> None:
        status = data.get("status")
        if status not in STATUSES:
            raise ValueError("'status' must be ok, duplicate or needs_human")
        if status == "duplicate":
            dup = data.get("duplicate_of")
            if not isinstance(dup, str) or not db.execute("SELECT 1 FROM questions WHERE id = ?", (dup,)).fetchone():
                raise ValueError("'duplicate_of' must be the id of a question that search_bank returned")
            return
        if status == "needs_human":
            if not str(data.get("notes_for_human", "")).strip():
                raise ValueError("'notes_for_human' must say what a human should look at")
            return
        check_shape(data)
        prove_by_running(data)
    return validate


def check_shape(data: dict) -> None:
    for key in ("statement", "input_format", "output_format", "examples", "tests", "solution", "brute_code", "key_points"):
        if key not in data:
            raise ValueError(f"missing key '{key}'")
    ex = data["examples"]
    if not isinstance(ex, list) or len(ex) != 2 or not all(
            isinstance(e, dict) and all(isinstance(e.get(k), str) for k in ("input", "output", "why")) for e in ex):
        raise ValueError("'examples' must be exactly 2 objects with string 'input', 'output' and 'why'")
    tests = data["tests"]
    if not isinstance(tests, list) or not 6 <= len(tests) <= 12 or not all(
            isinstance(t, dict) and isinstance(t.get("input"), str) and isinstance(t.get("output"), str) for t in tests):
        raise ValueError("'tests' must be 6-12 objects with string 'input' and 'output' (we asked for 8)")
    sol = data["solution"]
    if not isinstance(sol, dict) or not all(isinstance(sol.get(k), str) and sol[k].strip() for k in ("code_python", "time", "space", "dry_run")):
        raise ValueError("'solution' needs non-empty 'code_python', 'time', 'space' and 'dry_run'")
    kp = data["key_points"]
    if not isinstance(kp, list) or not 3 <= len(kp) <= 6 or not all(isinstance(k, str) and k.strip() for k in kp):
        raise ValueError("'key_points' must be 4-5 short strings")
    lines = [ln for ln in data["statement"].splitlines() if ln.strip()]
    if len(lines) > 4 or len(data["statement"]) > 450:
        raise ValueError("'statement' is too long: max 4 short lines")


def prove_by_running(data: dict) -> None:
    """Both programs must print every expected output. Moves code_python -> code (the name the app uses)."""
    sol = data["solution"]
    sol["code"] = textwrap.dedent(sol.pop("code_python")).strip("\n") + "\n"
    data["brute_code"] = textwrap.dedent(str(data["brute_code"])).strip("\n") + "\n"
    try:
        cases = [("example", n, e) for n, e in enumerate(data["examples"], 1)] + [("test", n, t) for n, t in enumerate(data["tests"], 1)]
        for kind, n, case in cases:
            for who, code in (("solution", sol["code"]), ("brute_code", data["brute_code"])):
                got = verify.run_python(code, case["input"])
                if not got.ok:
                    raise ValueError(f"{who} crashes on {kind} {n}: {got.error[:200]}")
                if verify.same(got.out, case["output"]) is False:
                    raise ValueError(f"{kind} {n}: {who} printed {got.out.strip()[:80]!r} but the expected output is "
                                     f"{case['output'].strip()[:80]!r}. Work it out by hand: which one is wrong?")
    except ValueError:
        sol["code_python"] = sol.pop("code")     # give the model its own field names back for the self-fix
        raise
    for t in data["tests"]:
        t["output"] = t["output"].strip()
