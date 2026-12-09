# DSA module: implementation plan (build this first)

**Decision:** build the DSA module completely first, launch it to real students, then add Aptitude, Core CS, Interview and Project Thinker on the same foundation.

## Plan update (2026-11-10): merged `newChange.md`

Build in this order. Each step ships something students can use.

1. **App shell + Home** ✅ done 2026-11-10
   - [x] Nav: Home | DSA (top on laptop, bottom tab bar on phone). Light/dark mode.
   - [x] Split `web/index.html` into `web/static/` CSS + JS files.
   - [x] Progress report: minutes today / this week, last-7-days bars, questions done, streak, level.
   - [x] Time tracking: counts only while the student is active on a problem.
   - [x] Today's mission (simple): 2 revisions from past problems + 1 new, ticks when done.
   - [x] "What should we build next?" vote card (instead of empty "Coming soon" tabs).
2. **Question bank (Week 2) → Our Questions page** ✅ built 2026-11-10 (content: topic 1 generated; run `pregenerate.py` for the rest): Topic → Pattern → Family, Guided mode,
   "Solve in compiler", Run (sample tests) + Submit (hidden tests), hint on failure.
<<<<<<< HEAD
3. **Sheet Tracker** ✅ done 2026-11-10: our own sheet + "My Sheet" (student pastes LeetCode links).
   Status To do / Done / Revise, notes icon, progress per topic, filters, search.
   Outside sheets (Striver, Love Babbar) only later, typed in by hand: title, topic,
   difficulty, link + credit. Never copy statements, never scrape.
4. **Notes + key points + recall quiz** ✅ done 2026-11-10, connected to revision (Week 4–5 work).
=======
3. **Sheet Tracker**: our own sheet + "My Sheet" (student pastes LeetCode links).
   Status To do / Done / Revise, notes icon, progress per topic, filters, search.
   Outside sheets (Striver, Love Babbar) only later, typed in by hand: title, topic,
   difficulty, link + credit. Never copy statements, never scrape.
4. **Notes + key points + recall quiz**, connected to revision (Week 4–5 work).
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
5. **Later:** 7-day planner with drag, Tech News (needs a legal daily source),
   Aptitude / Project / Core CS / Interview modules.

Not doing now: "Coming soon" tabs (taps with no feedback break the golden rule), and
per-area counts for modules that don't exist yet.

**Time:** about **8 weeks** to a beta with 20–50 students (2–3 hours a day, solo).
**Follows:** the core rules in `CLAUDE.md` (interactive and tempting; up to date and easy) and `docs/data-sources.md` (no scraping; own content + Codeforces API + links). The folder layout is in `CLAUDE.md` under "Next task".

---

## What the student gets at the end of 8 weeks

1. Log in → pick a target (company type, target date).
2. **DSA map:** topics → patterns → question families, unlocked like game levels.
3. **Today page:** 2 revisions (pseudocode) + 1 new question (guided steps), streak and XP.
4. **Guided mode:** understand → brute force → cost → key insight → right tool → write code.
5. **Code runner:** write code, run it on test cases, get a hint when it fails.
6. **DSA readiness score** with a clear gap: "DSA 52 / target 70: finish Sliding Window".

---

## Syllabus (what goes in the question bank)

MVP launches with the first **6 topics (~60 questions)**; the rest are added after launch.

| # | Topic | Patterns (subtopics) | In MVP |
|---|---|---|---|
| 1 | Arrays & Hashing | Frequency count, Prefix sum, Complement lookup | Yes |
| 2 | Two Pointers | Opposite ends, Same direction, Fast/slow | Yes |
| 3 | Sliding Window | Fixed size, Variable size | Yes |
| 4 | Stack | Matching brackets, Monotonic stack | Yes |
| 5 | Binary Search | On sorted array, On the answer | Yes |
| 6 | Linked List | Reversal, Fast/slow pointers, Merge | Yes |
| 7 | Recursion & Backtracking | Subsets, Permutations, Combinations | Later |
| 8 | Trees | Traversals, DFS/BFS, BST | Later |
| 9 | Heap | Top-K, Merge K | Later |
| 10 | Graphs | BFS/DFS, Topological sort, Shortest path | Later |
| 11 | Greedy | Intervals, Choices | Later |
| 12 | Dynamic Programming | 1D, Grid, Knapsack, Strings/LIS | Later |
| 13 | Strings & Bits | String tricks, Bit basics | Later |

Each pattern has 2–3 **families** (questions that share one trick), each family has 3–4 questions ordered easy → hard.

---

## Question format (one JSON per question)

```json
{
  "id": "arr-hash-complement-01",
  "topic": "Arrays & Hashing",
  "pattern": "Complement lookup",
  "family": "Pair with target sum",
  "order_in_family": 1,
  "difficulty": "Easy",
  "title": "Pair with target sum",
  "statement": "our own short statement",
  "examples": [{"input": "...", "output": "...", "why": "..."}],
  "tests": [{"input": "...", "output": "..."}],
  "steps": [ "5 guided steps: question, 3 options, answer, hint, wrong, explain" ],
  "solution": {"code_python": "...", "time": "O(n)", "space": "O(n)", "dry_run": "..."},
  "key_points": ["hash map of seen values", "look up target - x", "O(n) time", "handle no pair"],
  "practice_links": ["codeforces/leetcode link to a similar problem"],
  "checked": true,
  "updated_at": "2026-11-09"
}
```

---

## Week-by-week plan

### Week 1: foundation
- [ ] GitHub repo; move the current DSA Guide into the folder layout in `CLAUDE.md`.
- [ ] `llm/client.py`: shared `call_llm()` with Groq → Gemini → OpenRouter fallback, JSON self-fix loop, cache, usage log.
- [ ] `db.py` with tables: users, topics, patterns, families, questions, attempts, reviews, xp_events, streaks, readiness.
- [ ] Sign up / log in (email + hashed password, session cookie).
- [ ] Tests: fake-provider test for `call_llm`, schema validation test.

**Done when:** a logged-in student can use the existing guided mode and their attempt is saved.

### Week 2: question bank pipeline
- [x] `data/syllabus.json`: topics → patterns → families (MVP 6 topics).
- [x] `data/questions/*.json`: titles + one-line idea for ~60 questions (owner writes this list; AI fills the rest).
- [x] `scripts/pregenerate.py`: for each question, AI writes statement, examples, tests, steps, solution, key points.
- [x] **Auto-verify:** run the reference solution against all tests (our own code, run locally). Fail → regenerate.
- [x] **Checker agent:** checks steps are correct, simple (max 3 short lines each), and the answer index is right.
- [x] Codeforces API: attach 1–2 "practise more" links per pattern by tag and rating.
- [x] `scripts/seed_db.py`: load only checked questions into the database.

**Done when:** 60 checked questions are in the database, every solution passes its tests.

### Week 3: DSA map + guided mode + rewards
- [ ] Map page: topics as cards, patterns as levels (locked / unlocked / mastered), % progress.
- [ ] Guided mode reads steps from the database (no live generation needed).
- [ ] XP (10 per step, 5 with hint), streak counter, level-up animation.
- [ ] "Next question in this family" button after finishing.
- [ ] End-of-session teaser: "Tomorrow: the trick behind 3Sum".

**Done when:** a student can move through a pattern, earning XP, and see it on the map.

### Week 4: revision engine + Today page
- [ ] `services/revision.py`: boxes 0–4, intervals 1 → 3 → 7 → 15 → 30 days; remembered = up a box, partly = same, forgot = box 0, hints = max one box up.
- [ ] `daily_session()`: 2 due revisions (oldest first) + 1 new question (current family → next family → next pattern).
- [ ] Today page: 3 cards, progress bar, streak, "done for today" celebration.
- [ ] Tests for interval logic and daily session selection.

**Done when:** solved questions come back on the right days and the Today page is the main screen.

### Week 5: pseudocode revise + quick recall + mastery
- [ ] Revise screen: problem + "write your approach in 3–6 lines" + 3-minute timer.
- [ ] Prompt `pseudo_check`: compare with `key_points` → `{result: remembered|partly|forgot, hit: [...], missed: [...], tip}`.
- [ ] Show hit/missed points as ticks and crosses (instant, visual).
- [ ] "30-second recall" option: pick the pattern and complexity from choices.
- [ ] Pattern mastery: 3 in a row without hints → badge + next pattern unlocks.

**Done when:** revision takes 2–3 minutes per question and updates the schedule.

### Weeks 6–7: code editor + runner
- [ ] Code editor on the question page (CodeMirror or Monaco), Python first; C++ and Java later.
- [ ] Run code with Judge0 (hosted free tier or self-hosted). **Never run student code directly on our server.**
- [x] Run on sample tests ("Run") and hidden tests ("Submit"); show passed/failed per test.
- [ ] On failure: AI gives a hint based on the failing test case, not the solution.
- [ ] Guided mode's last step becomes "write it yourself" → runner, with "show solution" as a last resort (costs XP).

**Done when:** a student can write, run and submit code for all 60 questions.

### Week 8: readiness, polish, launch
- [ ] DSA readiness score (0–100): patterns mastered, difficulty reached, accuracy without hints, recency.
- [ ] Target by company type, with the gap shown on the dashboard.
- [ ] Weekly DSA mini test (5 mixed questions) + weekly progress card.
- [ ] Run the 5-question checklist on every screen; test on a phone.
- [ ] "Report a mistake" button on every question.
- [ ] Deploy (cheap/free host; check current free tiers).
- [ ] Beta with 20–50 students from the owner's college.

**Done when:** real students are using it daily.

---

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/login` | Accounts |
| GET | `/api/dsa/map` | Topics, patterns, progress, locks |
| GET | `/api/dsa/today` | 2 revisions + 1 new |
| GET | `/api/dsa/question/{id}` | Question with steps |
| POST | `/api/dsa/attempt` | Save step answers, XP |
| POST | `/api/dsa/revise/{id}` | Check pseudocode → update schedule |
| POST | `/api/dsa/run/{id}` | Run code on sample tests |
| POST | `/api/dsa/submit/{id}` | Run hidden tests, hint on failure |
| GET | `/api/dsa/readiness` | Score and gap |
| POST | `/api/dsa/report/{id}` | Report a mistake |

## Prompts to write (`llm/prompts/`)

| Prompt | Job |
|---|---|
| `question_fill` | Statement, examples, tests, solution, key points from a title + idea |
| `dsa_steps` | 5 guided steps (already built, in `app.py` as `SYSTEM_PROMPT`) |
| `checker` | Verify correctness and simplicity of steps |
| `pseudo_check` | Grade pseudocode against key points |
| `fail_hint` | Hint from a failing test, without giving the answer |

---

## Launch metrics (DSA beta)

| Metric | Target |
|---|---|
| Students back on day 2 | 50%+ |
| 7-day streak | 25%+ |
| Questions solved per active student per week | 10+ |
| Patterns mastered in first 4 weeks | 3+ |
| "Easy to understand" rating | 4/5+ |

## After DSA ships
1. Add topics 7–13 (about 2 per week).
2. Link dream company submissions to DSA patterns.
3. Start Aptitude using the same engine (generator templates + quiz mode).
