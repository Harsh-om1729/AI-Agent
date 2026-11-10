# AI Placement Guide: master document

> One file for everything: what we're building, how it must feel, where content comes from, the 8-week DSA plan, and how to run the app.
> Merged from `CLAUDE.md`, `README.md`, `docs/dsa-implementation-plan.md` and `docs/data-sources.md`.

> ## ⭐ Golden rule
> **This platform is used by real students, so it must always be interactive.**
> On every screen the student *does* something first, gets *instant feedback*, earns a *small reward*, and *sees progress*.
> Read-only, text-heavy or no feedback? Redesign it before shipping. (Details: [Section 3](#3-interactive-design-rules) and [Section 4](#4-game-mechanics).)

---

## Contents
1. [What we're building](#1-what-were-building)
2. [What the student gets](#2-what-the-student-gets)
3. [Interactive design rules](#3-interactive-design-rules)
4. [Game mechanics](#4-game-mechanics)
5. [Content and data rules](#5-content-and-data-rules)
6. [DSA syllabus](#6-dsa-syllabus)
7. [Question format](#7-question-format)
8. [Technical decisions](#8-technical-decisions)
9. [Current status](#9-current-status)
10. [How to run](#10-how-to-run)
11. [Folder layout](#11-folder-layout)
12. [8-week DSA plan](#12-8-week-dsa-plan)
13. [API endpoints](#13-api-endpoints)
14. [AI prompts](#14-ai-prompts)
15. [Launch metrics](#15-launch-metrics)
16. [After DSA ships](#16-after-dsa-ships)
17. [Troubleshooting](#17-troubleshooting)
18. [How to work with the owner](#18-how-to-work-with-the-owner)

---

## 1. What we're building

A fully guided, **interactive** placement-preparation platform for Indian college students. AI agents take a student from "where I am today" to "ready for my dream company".

**Five areas (final product):** DSA, Aptitude, Project Thinker, Core CS (DBMS, OS, CN, OOPs), Interview.

**Current focus: DSA only.** Build DSA completely, launch it to real students, then add the other modules on the same foundation.

| | |
|---|---|
| Time to DSA beta | about **8 weeks**, 2–3 hours a day, solo |
| Beta size | 20–50 students from the owner's college |
| Source of truth for what to build next | [Section 12: 8-week DSA plan](#12-8-week-dsa-plan) |

---

## 2. What the student gets

At the end of 8 weeks, a student's journey looks like this:

```
Log in → pick a target (company type, target date)
   ↓
DSA map: topics → patterns → question families, unlocked like game levels
   ↓
Today page: 2 revisions (pseudocode) + 1 new question (guided steps), streak and XP
   ↓
Guided mode: understand → brute force → cost → key insight → right tool → write code
   ↓
Code runner: write code, run it on test cases, get a hint when it fails
   ↓
DSA readiness score with a clear gap: "DSA 52 / target 70: finish Sliding Window"
```

---

## 3. Interactive design rules

Every feature must follow these. They are what make the platform feel like a game, not a textbook.

### 3.1 Interactive and tempting
- The student **does something within 10 seconds** on every screen. No walls of text.
- **Question first, explanation after.** Instant feedback on every answer.
- **Small wins all the time:** XP, streaks, levels, unlocking the next pattern.
- **Visible progress:** readiness score, progress bars.
- **End each session with a teaser for tomorrow.**

### 3.2 Up to date and easy to understand
- Simple English (Hinglish option later), short sentences.
- Max 2–3 short lines per explanation. Example before theory.
- Every AI prompt must say: *"Use very simple words. Max 2–3 short lines per explanation. Give an example first."*
- Every AI-made item goes through a checker before students see it.
- Content rows carry `updated_at`.

### 3.3 Checklist before finishing any feature
1. Does the student do something in the first 10 seconds?
2. Is any text block longer than 3 lines? Cut or split it.
3. Is there instant feedback and a small reward?
4. Is the content dated and correct?
5. Would a tired student at 11 pm still understand it?

---

## 4. Game mechanics

All the reward and progress rules in one place. Code for these lives in `app/services/` (`xp.py`, `revision.py`, `readiness.py`).

### 4.1 XP
| Action | XP |
|---|---|
| Guided step answered without a hint | 10 |
| Guided step answered with a hint | 5 |
| "Show solution" in the code runner | costs XP (last resort) |

### 4.2 Streaks and levels
- Streak counter on the Today page.
- Level-up animation when XP crosses a level.
- "Done for today" celebration when all 3 Today cards are finished.

### 4.3 The DSA map (unlocking)
- Topics are cards, patterns are levels: **locked → unlocked → mastered**, with % progress.
- **Pattern mastery:** 3 questions in a row without hints → badge + the next pattern unlocks.
- After finishing a question: **"Next question in this family"** button.

### 4.4 Revision engine (spaced repetition)
| Box | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Comes back after | 1 day | 3 days | 7 days | 15 days | 30 days |

- Remembered → up one box. Partly → same box. Forgot → box 0.
- Used hints → at most one box up.
- **Daily session:** 2 due revisions (oldest first) + 1 new question (current family → next family → next pattern).

### 4.5 Revise screen
- Problem + "write your approach in 3–6 lines" + **3-minute timer**.
- AI compares with the question's `key_points` → remembered / partly / forgot.
- Hit and missed points shown as **ticks and crosses** (instant, visual).
- Quicker option: **30-second recall**: pick the pattern and complexity from choices.

### 4.6 Readiness score (0–100)
- Built from: patterns mastered, difficulty reached, accuracy without hints, recency.
- Target set by company type; the dashboard shows the gap.
- Weekly DSA mini test (5 mixed questions) + weekly progress card.

### 4.7 Session teasers
- End of every session: a hook for tomorrow, e.g. *"Tomorrow: the trick behind 3Sum"*.

---

## 5. Content and data rules

### 5.1 Hard rules
- **Do NOT scrape** LeetCode, GeeksforGeeks, Glassdoor, LinkedIn or any site whose terms forbid it. LeetCode's terms explicitly forbid crawling and scraping; GeeksforGeeks states it owns the copyright on its questions. Copying risks legal trouble and getting the platform taken down.
- DSA problems: write **our own statements** (AI + checker). Codeforces official API for tags, ratings and links. Other sites = title + link only.
- Every reference solution **must pass its test cases** before a question is published.
- **Generate once, check, store, serve to everyone.** This keeps us inside free LLM limits.

### 5.2 Decision order for any source
1. **Official API?** Use it and follow its rate limits.
2. **Open license (MIT, CC BY, CC BY-SA)?** Use it with credit, following the license terms.
3. **Terms forbid it, or no license?** Store only the title + a link. Don't copy the text.
4. **Otherwise:** create our own content with AI → checker agent → (for code/maths) verify by running code.

### 5.3 Sources by module
| Module | Source | How |
|---|---|---|
| DSA | **Our own problem statements** (AI-written, checked) | Classic problems (two sum, sliding window max…) are general knowledge. Write our own statement, examples and tests. |
| DSA | **Codeforces official API** (`problemset.problems`) | Free: names, tags, difficulty ratings, links. Use for tagging and "practise more" links. Don't copy statements. |
| DSA | LeetCode / GfG / popular sheets | Reference only: decide which topics matter, store title + link. |
| DSA | GitHub repos with an open license | Check the LICENSE file first; credit the author. |
| Aptitude | **Generated by code + AI** | Python templates (time & work, percentages…) generate numbers and compute the answer; AI writes the explanation and shortcut. Answers are always correct. |
| Core CS | **Our own cards** (AI-written + checked) | Free textbooks (e.g. OSTEP) and Wikipedia (CC BY-SA, needs credit) as reference and links. |
| Interview | AI-generated questions + student submissions | Personalise from the student's resume and projects. |
| Dream company | **Student submissions** (main source) | "Share your drive experience" form + XP reward → company intel agent cleans and tags. Public experience pages: link only. |
| Tech news | **RSS feeds** + **Hacker News official API** | Summarise in our own words, always link the original. |

### 5.4 Quality checks
- Every AI-made item goes through the checker agent before students see it.
- DSA solutions run against test cases automatically.
- Aptitude answers are computed by code, not by the AI.
- **"Report a mistake"** button on every card.

*Not legal advice. For anything unclear, read the site's terms or ask the owner for permission.*

---

## 6. DSA syllabus

MVP launches with the first **6 topics (~60 questions)**; the rest are added after launch.

| # | Topic | Patterns | In MVP |
|---|---|---|---|
| 1 | Arrays & Hashing | Frequency count, Prefix sum, Complement lookup | ✅ |
| 2 | Two Pointers | Opposite ends, Same direction, Fast/slow | ✅ |
| 3 | Sliding Window | Fixed size, Variable size | ✅ |
| 4 | Stack | Matching brackets, Monotonic stack | ✅ |
| 5 | Binary Search | On sorted array, On the answer | ✅ |
| 6 | Linked List | Reversal, Fast/slow pointers, Merge | ✅ |
| 7 | Recursion & Backtracking | Subsets, Permutations, Combinations | Later |
| 8 | Trees | Traversals, DFS/BFS, BST | Later |
| 9 | Heap | Top-K, Merge K | Later |
| 10 | Graphs | BFS/DFS, Topological sort, Shortest path | Later |
| 11 | Greedy | Intervals, Choices | Later |
| 12 | Dynamic Programming | 1D, Grid, Knapsack, Strings/LIS | Later |
| 13 | Strings & Bits | String tricks, Bit basics | Later |

Each pattern has 2–3 **families** (questions that share one trick). Each family has 3–4 questions ordered easy → hard.

---

## 7. Question format

One JSON per question:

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

`key_points` powers the pseudocode revision check. `checked` must be `true` before a question reaches students.

---

## 8. Technical decisions

| Area | Decision |
|---|---|
| Backend | Python + FastAPI |
| Frontend | Plain HTML/JS (React only if really needed) |
| Database | SQLite to start |
| LLMs | Free tiers, all via the OpenAI-compatible client. Order: **Groq → Gemini → OpenRouter**. On failure or rate limit, fall back to the next. |
| Broken JSON | Self-fix loop: send the validation error back to the model and retry (max 3) |
| Content | Generate once, check, store in DB, serve to everyone |
| Student code | **Never run it on our own server.** Use Judge0 or another sandbox. |
| Privacy | Never send passwords or personal data to LLMs |

---

## 9. Current status

**Week 1 done (2026-11-09).** What a student can do now:

1. Open the site → **"Try Two Sum now"**: starts the guided demo in 1 click, no login.
2. Answer 5 steps: **understand → simplest idea → cost → key insight → right tool**. +10 XP per step (+5 with a hint), wrong answers shake, right answers pop.
3. Finish → XP count-up, confetti, the code + dry run, and a teaser for what's next.
4. **"Sign up & save your XP"** → account created and the demo attempt is saved.
5. Logged in: paste any problem, see streak 🔥, level bar, "done for today" status, last 5 problems. Level-up pop-up when a level is crossed.

| Path | What it does |
|---|---|
| `run.py` | One-command start: makes `.venv`, installs packages, starts the server |
| `app/main.py` | Starts the web server, creates DB tables on startup, serves `web/index.html` |
| `app/config.py` | All settings (paths, cookie, provider list) from `.env` |
| `app/db.py` | SQLite tables: users, sessions, topics, patterns, families, questions, attempts, reviews, xp_events, streaks, readiness, llm_cache, llm_usage |
| `app/llm/client.py` | `call_llm()`: cache → Groq → Gemini → OpenRouter, JSON self-fix loop (max 3), usage log |
| `app/llm/prompts/dsa_steps.py` | The teacher prompt (`SYSTEM_PROMPT`) + `validate()` |
| `app/agents/dsa_steps.py` | Problem → 5 steps; demo mode when no key is set |
| `app/services/auth.py` | Sign up, log in, hashed passwords (PBKDF2), session tokens (only hashes stored) |
| `app/services/xp.py` | XP per step, levels, streaks (India time), saving attempts |
| `app/services/revision.py`, `readiness.py` | Placeholders for Week 4 and Week 8 |
| `app/routers/auth.py`, `dsa.py` | The API endpoints |
| `web/index.html` | The student's page |
| `data/sample_two_sum.json` | Demo problem |
| `tests/` | 27 tests (fake AI provider, no real API calls) |

**How a pasted problem flows:**
```
Student pastes problem (must be logged in: protects the free AI quota)
        ↓
call_llm(): seen before? → answer from llm_cache (free, instant)
        ↓ no
Groq ──fail──→ Gemini ──fail──→ OpenRouter      (free-model fallback, every try logged in llm_usage)
        ↓
AI returns JSON with 5 steps → validate()
        ↓ broken?  send the error back to the AI, it fixes itself (max 3 tries)
web/index.html shows one step at a time → finish → POST /api/dsa/attempt (server works out the XP)
```

Change how the AI teaches by editing `SYSTEM_PROMPT` in `app/llm/prompts/dsa_steps.py`.

**Tested:** 27 automated tests + a live run of demo → sign up → save → progress.
**Not yet tested:** with a real API key; on a real phone.

---

## 10. How to run

1. Install Python 3.10 or newer.
2. (Optional) Copy `.env.example` to `.env` and paste at least one free key:
   - Groq: https://console.groq.com/keys
   - Gemini: https://aistudio.google.com/apikey
   - OpenRouter: https://openrouter.ai/keys

   No key? It still runs in **demo mode** with the Two Sum problem.
3. Start the app (one command; the first run installs everything by itself):
   ```
   python3 run.py
   ```
4. Open http://127.0.0.1:8000

`uvicorn app.main:app --reload` (inside `.venv`) and the old `uvicorn app:app` also still work.

**Run the tests:** `python -m pytest`
**Database:** `data/app.db` (created automatically, not committed). Delete it to start fresh.

---

## 11. Folder layout

```
app/
├── main.py, config.py, db.py
├── llm/
│   ├── client.py        call_llm(): fallback + self-fix + cache + usage log
│   └── prompts/         dsa_steps (done); question_fill, checker, pseudo_check, fail_hint (later)
├── agents/              dsa_steps.py
├── services/            auth.py, xp.py, revision.py, readiness.py
└── routers/             auth.py, dsa.py, deps.py
web/                     index.html
data/                    sample_two_sum.json, app.db; syllabus.json + questions/*.json in Week 2
scripts/                 pregenerate.py, seed_db.py (Week 2), build_index.py (doubt helper)
tests/
```

---

## 12. 8-week DSA plan

### Week 1: foundation ✅ done
- [ ] GitHub repo (not created yet: the owner does this; see section 9)
- [x] Move the starter into the folder layout above.
- [x] `llm/client.py`: shared `call_llm()` with Groq → Gemini → OpenRouter fallback, JSON self-fix loop, cache, usage log.
- [x] `db.py` with tables: users, topics, patterns, families, questions, attempts, reviews, xp_events, streaks, readiness.
- [x] Sign up / log in (email + hashed password, session cookie).
- [x] Tests: fake-provider test for `call_llm`, schema validation test.
- [x] Extra (golden rule): demo without login, "save your XP" sign-up, streak + level bar + level-up, teaser.

**Done when:** a logged-in student can use the existing guided mode and their attempt is saved.

### Week 2: question bank pipeline ← **next task**
- [ ] `data/syllabus.json`: topics → patterns → families (MVP 6 topics).
- [ ] `data/questions/*.json`: titles + one-line idea for ~60 questions (owner writes this list; AI fills the rest).
- [ ] `scripts/pregenerate.py`: AI writes statement, examples, tests, steps, solution, key points for each question.
- [ ] **Auto-verify:** run the reference solution against all tests locally. Fail → regenerate.
- [ ] **Checker agent:** steps are correct, simple (max 3 short lines each), answer index is right.
- [ ] Codeforces API: attach 1–2 "practise more" links per pattern by tag and rating.
- [ ] `scripts/seed_db.py`: load only checked questions into the database.

**Done when:** 60 checked questions are in the database and every solution passes its tests.

### Week 3: DSA map + guided mode + rewards
- [ ] Map page: topics as cards, patterns as levels (locked / unlocked / mastered), % progress.
- [ ] Guided mode reads steps from the database (no live generation).
- [ ] XP (10 per step, 5 with hint), streak counter, level-up animation.
- [ ] "Next question in this family" button.
- [ ] End-of-session teaser.

**Done when:** a student can move through a pattern, earning XP, and see it on the map.

### Week 4: revision engine + Today page
- [ ] `services/revision.py`: boxes and intervals from [4.4](#44-revision-engine-spaced-repetition).
- [ ] `daily_session()`: 2 due revisions + 1 new question.
- [ ] Today page: 3 cards, progress bar, streak, "done for today" celebration.
- [ ] Tests for interval logic and daily session selection.

**Done when:** solved questions come back on the right days and the Today page is the main screen.

### Week 5: pseudocode revise + quick recall + mastery
- [ ] Revise screen with 3-minute timer (see [4.5](#45-revise-screen)).
- [ ] Prompt `pseudo_check` → `{result: remembered|partly|forgot, hit: [...], missed: [...], tip}`.
- [ ] Hit/missed points as ticks and crosses.
- [ ] 30-second recall option.
- [ ] Pattern mastery: 3 in a row without hints → badge + next pattern unlocks.

**Done when:** revision takes 2–3 minutes per question and updates the schedule.

### Weeks 6–7: code editor + runner
- [ ] Code editor on the question page (CodeMirror or Monaco), Python first; C++ and Java later.
- [ ] Run code with Judge0 (hosted free tier or self-hosted). **Never on our server.**
- [ ] "Run" on sample tests, "Submit" on hidden tests; show passed/failed per test.
- [ ] On failure: AI hint based on the failing test, not the solution.
- [ ] Guided mode's last step becomes "write it yourself" → runner; "show solution" is a last resort (costs XP).

**Done when:** a student can write, run and submit code for all 60 questions.

### Week 8: readiness, polish, launch
- [ ] DSA readiness score (see [4.6](#46-readiness-score-0100)).
- [ ] Target by company type, gap shown on the dashboard.
- [ ] Weekly mini test + weekly progress card.
- [ ] Run the [design checklist](#33-checklist-before-finishing-any-feature) on every screen; test on a phone.
- [ ] "Report a mistake" button on every question.
- [ ] Deploy (cheap/free host; check current free tiers).
- [ ] Beta with 20–50 students from the owner's college.

**Done when:** real students are using it daily.

---

## 13. API endpoints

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

---

## 14. AI prompts

Stored in `app/llm/prompts/`. Every prompt includes the simple-words rule from [3.2](#32-up-to-date-and-easy-to-understand).

| Prompt | Job |
|---|---|
| `question_fill` | Statement, examples, tests, solution, key points from a title + idea |
| `dsa_steps` | 5 guided steps (built: `app/llm/prompts/dsa_steps.py`) |
| `checker` | Verify correctness and simplicity of steps |
| `pseudo_check` | Grade pseudocode against key points |
| `fail_hint` | Hint from a failing test, without giving the answer |

---

## 15. Launch metrics

| Metric | Target |
|---|---|
| Students back on day 2 | 50%+ |
| 7-day streak | 25%+ |
| Questions solved per active student per week | 10+ |
| Patterns mastered in first 4 weeks | 3+ |
| "Easy to understand" rating | 4/5+ |

---

## 16. After DSA ships

1. Add topics 7–13 (about 2 per week).
2. Link dream company submissions to DSA patterns.
3. Start **Aptitude** on the same engine (generator templates + quiz mode).
4. Then Core CS, Interview and Project Thinker, same idea with different prompts.
5. Later idea: **leaderboard with friends**.

---

## 17. Troubleshooting

- **"All providers failed"**: check your key in `.env`. A provider may have renamed its model; set `GROQ_MODEL` / `GEMINI_MODEL` / `OPENROUTER_MODEL` in `.env` to a name from that provider's model list.
- **Slow first answer**: normal; free models can take 10–20 seconds.

---

## 18. How to work with the owner

- The owner is a student learning as they build. Explain changes in simple English, step by step.
- Build in small, runnable steps; run and test after each step.
- Keep this document updated, especially [How to run](#10-how-to-run) and the [plan checkboxes](#12-8-week-dsa-plan).
