"""Measure the RAG search and the "same mistake" threshold with the REAL embedding model (BGE-small).

    .venv/bin/python scripts/eval_rag.py              # prints a report
    .venv/bin/python scripts/eval_rag.py --json out.json

1. Retrieval: one student-style doubt per problem in our list (no answer words copied from our notes).
   For each doubt we search the index and check where the right problem lands.
   Two settings: "doubt only" (how the tutor's search_knowledge tool searches)
   and "title + doubt" (how the Revise-mode doubt box searches).
   Metrics: Recall@1, Recall@3, Recall@5 and MRR, counted per problem (a problem's 2 chunks count once).
2. Same-mistake threshold (revise.SAME): 20 pairs that mean the same thing vs 80 unrelated pairs.
   Shows how many pairs each threshold calls "the same", and the best threshold on this small set.
Reads data/app.db (the chunks table must be built: scripts/build_index.py). Changes nothing.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

DOUBTS = {
    "two-sum": "how do I find two numbers that add up to a target in one pass?",
    "contains-duplicate": "fastest way to tell if any value appears twice in a list?",
    "valid-anagram": "how to check if two words use exactly the same letters?",
    "group-anagrams": "how to put words with the same letters into the same bucket?",
    "top-k-frequent-elements": "how to get the k most common numbers faster than sorting?",
    "product-of-array-except-self": "how to compute the product of all other elements without using division?",
    "longest-consecutive-sequence": "how to find the longest run like 1,2,3,4 in an unsorted array in O(n)?",
    "valid-palindrome": "how to check a sentence reads the same backwards, ignoring spaces and punctuation?",
    "3sum": "how to find all triplets that sum to zero without duplicates?",
    "container-with-most-water": "why do we move the shorter line inward when maximizing the area between two lines?",
    "trapping-rain-water": "how much water can be stored between bars after it rains?",
    "best-time-to-buy-and-sell-stock": "how to get the max profit from one buy and one sell?",
    "longest-substring-without-repeating-characters": "longest stretch of a string where all characters are distinct?",
    "longest-repeating-character-replacement": "longest window where I may change at most k letters to make them all the same?",
    "minimum-window-substring": "smallest part of s that contains every character of t?",
    "valid-parentheses": "how to check brackets are balanced and properly nested?",
    "min-stack": "how to get the minimum of a stack in O(1) time?",
    "daily-temperatures": "for each day, how many days until a warmer one?",
    "binary-search": "how to find a target in a sorted array in log n time?",
    "search-in-rotated-sorted-array": "how to search a sorted array that was shifted at some pivot?",
    "find-minimum-in-rotated-sorted-array": "how to find the smallest element after a sorted array got rotated?",
    "koko-eating-bananas": "how to find the minimum eating speed to finish all piles within h hours?",
    "reverse-linked-list": "how to reverse the next pointers of a singly linked list?",
    "merge-two-sorted-lists": "how to join two sorted linked lists into one sorted list?",
    "linked-list-cycle": "how to detect if a linked list loops back on itself?",
    "remove-nth-node-from-end-of-list": "how to delete the k-th node counting from the end in one pass?",
    "subsets": "how to generate every possible subset of a set?",
    "permutations": "how to list all orderings of distinct numbers?",
    "combination-sum": "find all combinations that add up to a target when numbers can be reused",
    "maximum-depth-of-binary-tree": "how deep is a binary tree?",
    "invert-binary-tree": "how to mirror a binary tree by swapping left and right children?",
    "lowest-common-ancestor-of-a-binary-search-tree": "lowest shared parent of two nodes in a binary search tree?",
    "binary-tree-level-order-traversal": "how to print a tree level by level?",
    "validate-binary-search-tree": "how to check that a tree follows the BST ordering rule everywhere?",
    "kth-largest-element-in-an-array": "how to find the k-th biggest number without fully sorting?",
    "merge-k-sorted-lists": "how to merge many sorted linked lists efficiently?",
    "number-of-islands": "how to count connected groups of land cells in a grid?",
    "clone-graph": "how to make a deep copy of a graph with its neighbours?",
    "course-schedule": "can all courses be finished given prerequisites, i.e. is there a cycle in the dependencies?",
    "rotting-oranges": "minimum minutes until every fresh orange in the grid turns rotten?",
    "maximum-subarray": "largest sum of a contiguous subarray?",
    "jump-game": "can I reach the last index if each value is the maximum jump length?",
    "climbing-stairs": "number of ways to reach the top taking 1 or 2 steps at a time?",
    "house-robber": "max money from houses when you cannot take two adjacent ones?",
    "coin-change": "fewest coins needed to make an amount?",
    "longest-increasing-subsequence": "length of the longest strictly increasing subsequence?",
    "longest-common-subsequence": "longest subsequence shared by two strings?",
    "single-number": "every number appears twice except one; find it with O(1) space",
    "number-of-1-bits": "how to count the set bits in an integer?",
    "longest-palindromic-substring": "longest substring that reads the same both ways?",
}

# (a key point, a student's way of saying the same thing)
SAME_PAIRS = [
    ("hash map from value to index", "keep a dictionary that maps each number to its position"),
    ("look up target - x before storing x", "check whether the complement is already saved before inserting the current number"),
    ("handle the empty array", "what if the list has no elements"),
    ("O(n) time, O(n) space", "linear time and linear extra memory"),
    ("sort the intervals by start time", "order the intervals by their beginning"),
    ("use a dummy head node", "start with a fake node before the real head"),
    ("fast pointer moves two steps, slow moves one", "one pointer jumps by 2 while the other goes by 1"),
    ("move the pointer at the shorter line", "shift whichever side is lower"),
    ("expand the window until it is valid, then shrink from the left", "grow the right end and pull the left end in once the condition holds"),
    ("use a min-heap of size k", "keep only k items in a smallest-on-top priority queue"),
    ("dp[i] = max(dp[i-1], dp[i-2] + nums[i])", "best at i is either skip this house or take it plus the best two back"),
    ("mark visited cells so you don't count them twice", "flag cells already seen to avoid revisiting"),
    ("check mid against the right end to find the sorted half", "compare the middle with the last element to know which half is sorted"),
    ("push indexes on a stack and pop while the current value is bigger", "keep a decreasing stack of positions and pop smaller ones"),
    ("XOR all numbers; pairs cancel out", "xor everything together since equal numbers give zero"),
    ("count in-degrees and start BFS from nodes with zero", "begin with courses that have no prerequisites and remove their edges"),
    ("backtrack: choose, recurse, undo the choice", "add the element, explore, then remove it again"),
    ("pass min and max bounds down the recursion", "carry the allowed range for each subtree"),
    ("reset the running sum to zero when it becomes negative", "drop the current sum if it goes below zero and start fresh"),
    ("binary search on the answer (speed) and check feasibility", "guess a speed with binary search and test if it finishes in time"),
]
SHIFTS = (3, 5, 7, 11)   # unrelated pairs: key point i with the paraphrase of pair i + shift -> 80 pairs


def retrieval(db, embed_fn, with_title: bool) -> dict:
    from app.rag.search import search
    titles = {r["id"]: r["title"] for r in db.execute("SELECT id, title FROM problems WHERE checked = 1")}
    ranks = {}
    for pid, doubt in DOUBTS.items():
        if pid not in titles:
            continue
        query = f"{titles[pid]} {doubt}" if with_title else doubt
        hits = search(db, query, k=40, embed_fn=embed_fn, source="problems")
        order = list(dict.fromkeys(h["problem_id"] for h in hits))      # problem-level ranking
        ranks[pid] = order.index(pid) + 1 if pid in order else None
    n = len(ranks)
    r_at = lambda k: sum(1 for r in ranks.values() if r and r <= k) / n   # noqa: E731
    return {"n": n, "recall@1": r_at(1), "recall@3": r_at(3), "recall@5": r_at(5),
            "mrr": sum(1 / r for r in ranks.values() if r) / n, "misses_at_1": sorted(p for p, r in ranks.items() if r != 1),
            "ranks": ranks}


def threshold(embed_fn) -> dict:
    a = embed_fn([p[0] for p in SAME_PAIRS])
    b = embed_fn([p[1] for p in SAME_PAIRS])
    n = len(SAME_PAIRS)
    same = [float(a[i] @ b[i]) for i in range(n)]
    diff = [float(a[i] @ b[(i + s) % n]) for s in SHIFTS for i in range(n)]
    rows = []
    for t in np.round(np.arange(0.60, 0.951, 0.01), 2):
        tp = sum(x >= t for x in same); fp = sum(x >= t for x in diff)
        acc = (tp + sum(x < t for x in diff)) / (len(same) + len(diff))
        rows.append({"t": float(t), "same_caught": tp / n, "unrelated_merged": fp / len(diff), "accuracy": acc})
    best = max(rows, key=lambda r: (r["accuracy"], -abs(r["t"] - 0.82)))
    at = lambda t: next(r for r in rows if abs(r["t"] - t) < 1e-9)   # noqa: E731
    return {"same": same, "unrelated": diff, "current": at(0.82), "best": best, "table": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="also save the full results here")
    args = ap.parse_args()
    from app.db import get_db
    from app.rag.embed import embed
    with get_db() as db:
        if not db.execute("SELECT 1 FROM chunks WHERE problem_id IS NOT NULL").fetchone():
            raise SystemExit("No problem chunks yet. Run: .venv/bin/python scripts/build_index.py")
        res = {"doubt_only": retrieval(db, embed, False), "title_and_doubt": retrieval(db, embed, True)}
    res["threshold"] = threshold(embed)
    for name in ("doubt_only", "title_and_doubt"):
        r = res[name]
        print(f"{name:16} n={r['n']}  R@1={r['recall@1']:.2f}  R@3={r['recall@3']:.2f}  R@5={r['recall@5']:.2f}  MRR={r['mrr']:.3f}"
              f"  wrong at 1: {', '.join(r['misses_at_1']) or '-'}")
    t = res["threshold"]
    print(f"same-meaning pairs: mean {np.mean(t['same']):.3f} (min {min(t['same']):.3f}); unrelated: mean {np.mean(t['unrelated']):.3f}"
          f" (max {max(t['unrelated']):.3f})")
    for label, r in (("current 0.82", t["current"]), (f"best {t['best']['t']:.2f}", t["best"])):
        print(f"threshold {label}: same caught {r['same_caught']:.0%}, unrelated merged {r['unrelated_merged']:.0%}, accuracy {r['accuracy']:.0%}")
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
