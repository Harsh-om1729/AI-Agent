"""Make simulated students for the Smart Revision Coach ML project.

Why: the app has no real students yet. This script makes believable data with the SAME
columns as the real tables (memory_reviews, user_problems, time_log, xp_events), so the
same notebooks and models work on real data later.

How a simulated student behaves:
- Memory: chance to remember = exp(-days_since_last_review / strength).
  Strength grows with the box (1-3-7-15-30 day gaps), skill, and easier problems.
- Habit: chance to open the app each day depends on discipline, weekend, a late night
  yesterday, too many pending revisions, failures yesterday and the current streak.
- Time: minutes per revision depend on difficulty (not a straight line), box, skill.

Real-world mess is added ON PURPOSE (for Unit I preprocessing):
- missing values (timer not recorded, college year not filled),
- outliers (student left the tab open: 60-240 "minutes"),
- class imbalance (most revisions are "remembered").

Run:  .venv/bin/python ml/data/simulate.py   (makes ml/data/generated/*.csv)
"""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS_DIR = ROOT / "data" / "problems"
OUT_DIR = Path(__file__).resolve().parent / "generated"

GAPS = [1, 3, 7, 15, 30]                     # same as app/services/memory.py
DIFF_NUM = {"Easy": 1, "Medium": 2, "Hard": 3}
BRANCHES = ["CSE", "IT", "ECE", "EE", "ME"]
START = date(2026, 6, 1)


def load_problems():
    rows = []
    for f in sorted(PROBLEMS_DIR.glob("*.json")):
        p = json.loads(f.read_text())
        rows.append({"problem_id": p["id"], "topic": p["topic"], "pattern": p["pattern"],
                     "difficulty": p["difficulty"]})
    return pd.DataFrame(rows)


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def make_students(n, rng):
    return pd.DataFrame({
        "student_id": np.arange(1, n + 1),
        "branch": rng.choice(BRANCHES, n, p=[0.40, 0.20, 0.18, 0.12, 0.10]),
        "year": rng.choice([2, 3, 4], n, p=[0.25, 0.45, 0.30]).astype(float),
        "skill": rng.normal(0, 1, n).round(3),            # hidden in real life, kept for checking
        "discipline": rng.normal(0, 1, n).round(3),       # hidden
        "night_owl": (rng.random(n) < 0.35).astype(int),  # hidden
        "daily_cap": rng.choice([3, 5, 8], n, p=[0.25, 0.55, 0.20]),
    })


def simulate_student(s, problems, days, rng):
    """Play one student day by day. Returns (reviews rows, daily rows)."""
    topic_skill = {t: rng.normal(0, 0.5) for t in problems["topic"].unique()}
    order = rng.permutation(len(problems))          # order in which they solve problems
    next_new = 0
    mine = {}                                       # problem index -> state
    reviews, daily = [], []
    streak, late_yesterday, fails_yesterday = 0, 0, 0

    for d in range(days):
        today = START + timedelta(days=d)
        weekday = today.weekday()
        due = [i for i, st in mine.items() if st["due"] <= d]
        pending = len(due)

        # ---- will the student open the app today? ----
        logit = (1.2 + 0.9 * s.discipline
                 - 0.6 * (weekday >= 5)                       # weekend slack
                 - 0.9 * late_yesterday                       # tired after a late night
                 - 0.08 * min(max(0, pending - s.daily_cap), 10)  # too much pending = scary
                 - 0.5 * min(fails_yesterday, 3) / 3
                 + 0.35 * min(streak, 7) / 7 * 2              # streak keeps them going
                 - 1.2 * (75 <= d <= 85))                     # mid-sem exams
        active = rng.random() < sigmoid(logit)

        row = {"student_id": s.student_id, "date": today.isoformat(), "weekday": weekday,
               "active": int(active), "pending_due": pending, "revisions": 0, "new_added": 0,
               "forgot": 0, "xp": 0, "seconds": 0, "session_hour": np.nan, "streak": 0}
        if not active:
            streak, late_yesterday, fails_yesterday = 0, 0, 0
            daily.append(row)
            continue

        hour = int(rng.choice([22, 23, 0, 1]) if s.night_owl and rng.random() < 0.7
                   else rng.choice(range(7, 22)))
        late = int(hour >= 23 or hour <= 2)
        row["session_hour"] = hour

        # ---- revise due problems, oldest first, up to the daily cap ----
        due.sort(key=lambda i: mine[i]["due"])
        fails = 0
        for i in due[: s.daily_cap]:
            st = mine[i]
            p = problems.iloc[i]
            dn = DIFF_NUM[p.difficulty]
            days_since = d - st["last"]
            strength = (GAPS[st["box"]] * 5.0 * np.exp(0.35 * s.skill + topic_skill[p.topic])
                        / (0.7 + 0.3 * dn) * (1.25 if st["rating"] == "easy" else 1.0))
            p_rem = np.exp(-days_since / strength) - 0.06 * late
            # "partly" (half remembered) is common when memory is half there, rare when it is gone
            u = rng.random()
            result = "remembered" if u < p_rem else ("partly" if u < p_rem + 0.6 * (1 - p_rem) * (0.25 + max(p_rem, 0)) else "forgot")
            mode = "write" if rng.random() < 0.6 else "recall"

            # minutes: grows faster than a straight line with difficulty (polynomial)
            minutes = ((2.0 + 1.2 * dn + 0.9 * dn ** 2) * np.exp(-0.12 * st["box"])
                       * np.exp(-0.15 * s.skill) * (1.35 if result == "forgot" else 1.0)
                       * (1.3 if mode == "write" else 0.6) * rng.lognormal(0, 0.25))
            if rng.random() < 0.02:                           # tab left open
                minutes = rng.uniform(60, 240)

            box_before = st["box"]
            if result == "remembered":
                st["box"] = min(st["box"] + 1, 4)
            elif result == "forgot":
                st["box"] = 0
                fails += 1
            st["due"] = d + GAPS[st["box"]]
            st["last"] = d
            st["reviews"] += 1

            reviews.append({
                "student_id": s.student_id, "problem_id": p.problem_id, "topic": p.topic,
                "pattern": p.pattern, "difficulty": p.difficulty, "first_rating": st["rating"],
                "mode": mode, "box_before": box_before, "box_after": st["box"],
                "days_since_last": days_since, "days_late": d - (st["due_was"]),
                "review_no": st["reviews"], "session_hour": hour, "weekday": weekday,
                "minutes": round(minutes, 2), "result": result, "date": today.isoformat(),
            })
            st["due_was"] = st["due"]
            row["xp"] += {"remembered": 5, "partly": 3, "forgot": 1}[result]
            row["seconds"] += int(minutes * 60) if minutes < 60 else 0
        row["revisions"] = min(len(due), s.daily_cap)
        row["forgot"] = fails

        # ---- add 0-3 newly solved problems ----
        for _ in range(rng.choice([0, 1, 1, 2, 3])):
            if next_new >= len(order):
                break
            i = order[next_new]
            next_new += 1
            dn = DIFF_NUM[problems.iloc[i].difficulty]
            r = rng.random() + 0.15 * s.skill - 0.15 * (dn - 1)
            rating = "easy" if r > 0.6 else ("hints" if r > 0.3 else "struggled")
            box = 1 if rating == "easy" else 0
            mine[i] = {"box": box, "due": d + GAPS[box], "due_was": d + GAPS[box], "last": d,
                       "rating": rating, "reviews": 0}
            row["new_added"] += 1
            row["xp"] += 2
            row["seconds"] += int(rng.uniform(5, 20) * 60)

        streak += 1
        row["streak"] = streak
        late_yesterday, fails_yesterday = late, fails
        daily.append(row)
    return reviews, daily


def add_mess(students, reviews, rng):
    """Missing values like a real app has."""
    miss = rng.random(len(reviews)) < 0.05               # timer did not record
    reviews.loc[miss, "minutes"] = np.nan
    students.loc[rng.random(len(students)) < 0.08, "year"] = np.nan   # profile not filled


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", type=int, default=400)
    ap.add_argument("--days", type=int, default=120)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    problems = load_problems()
    students = make_students(args.students, rng)
    all_reviews, all_daily = [], []
    for s in students.itertuples():
        r, dl = simulate_student(s, problems, args.days, rng)
        all_reviews += r
        all_daily += dl

    reviews = pd.DataFrame(all_reviews)
    daily = pd.DataFrame(all_daily)
    add_mess(students, reviews, rng)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    students.to_csv(OUT_DIR / "students.csv", index=False)
    reviews.to_csv(OUT_DIR / "reviews.csv", index=False)
    daily.to_csv(OUT_DIR / "daily.csv", index=False)
    problems.to_csv(OUT_DIR / "problems.csv", index=False)

    print(f"students: {len(students)}  reviews: {len(reviews)}  daily rows: {len(daily)}")
    print("result share:", reviews["result"].value_counts(normalize=True).round(3).to_dict())
    print("active share:", round(daily["active"].mean(), 3))
    print(f"saved to {OUT_DIR}")


if __name__ == "__main__":
    main()
