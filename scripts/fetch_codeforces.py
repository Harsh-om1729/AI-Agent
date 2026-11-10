"""Pick 2 "practise more" Codeforces problems per pattern, using the OFFICIAL Codeforces API.

Run once (and again whenever you want fresh picks):
    .venv/bin/python scripts/fetch_codeforces.py
Saves data/codeforces_links.json. We store only name + rating + link (no statements).
"""
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://codeforces.com/api/problemset.problems?tags="

# pattern id -> (Codeforces tag, min rating, max rating). Codeforces has no stack / linked list tags.
PATTERNS = {
    "arr-freq": ("hashing", 1000, 1300),
    "arr-prefix": ("implementation", 900, 1200),
    "arr-complement": ("hashing", 1200, 1500),
    "tp-opposite": ("two pointers", 1000, 1300),
    "tp-same": ("two pointers", 800, 1100),
    "tp-fastslow": ("two pointers", 1300, 1600),
    "sw-fixed": ("two pointers", 1100, 1400),
    "sw-variable": ("two pointers", 1400, 1700),
    "stk-brackets": ("expression parsing", 1000, 1700),
    "stk-monotonic": ("data structures", 1300, 1600),
    "bs-sorted": ("binary search", 1000, 1300),
    "bs-answer": ("binary search", 1300, 1600),
}


def fetch(tag: str) -> list[dict]:
    req = urllib.request.Request(API + urllib.parse.quote(tag), headers={"User-Agent": "placement-guide-content-script"})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.loads(res.read().decode())
    if body.get("status") != "OK":
        raise RuntimeError(body.get("comment", "Codeforces API error"))
    return body["result"]["problems"]


def main() -> None:
    cache: dict[str, list[dict]] = {}
    used: set[str] = set()
    out = {"source": "Codeforces API problemset.problems", "updated_at": date.today().isoformat(), "patterns": {}}
    for pattern, (tag, lo, hi) in PATTERNS.items():
        if tag not in cache:
            cache[tag] = fetch(tag)
            time.sleep(2.1)   # Codeforces asks for at most 1 call every 2 seconds
        picks = []
        # newest contests first, inside the rating band, never the same problem twice
        for p in sorted(cache[tag], key=lambda p: -p.get("contestId", 0)):
            key = f"{p.get('contestId')}{p.get('index')}"
            if lo <= p.get("rating", 0) <= hi and key not in used and "contestId" in p:
                used.add(key)
                picks.append({"name": p["name"], "rating": p["rating"],
                              "url": f"https://codeforces.com/problemset/problem/{p['contestId']}/{p['index']}"})
            if len(picks) == 2:
                break
        out["patterns"][pattern] = picks
        print(f"{pattern:16} {tag:20} " + ", ".join(f"{p['name']} ({p['rating']})" for p in picks))
    (ROOT / "data" / "codeforces_links.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("\nSaved data/codeforces_links.json")


if __name__ == "__main__":
    main()
