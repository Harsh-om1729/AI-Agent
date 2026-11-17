# DSA module: implementation plan (revision-first)

**Decision (2026-11-12):** the DSA module launches as a **revision tool**. Students solve problems anywhere (LeetCode, Striver's sheet, Codeforces) and come to us so they don't forget them.

**One-line pitch:** "Solve anywhere, revise here."

**Why this change:** we can't beat LeetCode or Striver on question count, and we don't need to. Neither has a revision system, and "I solved it two weeks ago and forgot it" is every student's problem.

**Time:** about **4 weeks** to a beta with 20–50 students (2–3 hours a day, solo). The earlier plan was 8 weeks.
**Follows:** core rules in `placement-guide-blueprint.md` (interactive and tempting; up to date and easy) and `data-sources.md` (no scraping; own content + links).

---

## What the student gets at the end of 4 weeks

1. Sign up → tick the problems they have already solved → a revision queue exists on day one.
2. **Add a problem in under 10 seconds:** search by name, tap "I solved this", rate how it went.
3. **Today page:** the problems due today, with the time needed ("3 problems, 6 minutes").
4. **Revise in 2–3 minutes:** write the approach in 3–6 lines, get ticks and crosses against the key points.
5. **30-second recall** for busy days: pick the pattern and complexity from choices.
6. **Memory dashboard:** "42 in memory, 5 fading, 3 forgotten" plus the patterns they keep forgetting.
7. **Daily reminder** that names a real problem: "Do you still remember Trapping Rain Water?"
8. **Notebook:** all the mistakes go there: the ones you log, plus the key points you missed while revising.

## What is not in the MVP

| Dropped for now | Why |
|---|---|
| Code editor and runner | Students code on LeetCode; we only check the approach |
| Our own 60-question bank with guided steps | Replaced by a list of popular problems with key points only |
| DSA map with locked levels | Not needed for revision; comes back with guided learning |
| Readiness score by company type | Replaced by the simpler memory dashboard |

Guided mode (already built) stays as a bonus: offered only when a revision result is "Forgot".

---

## Problem list (replaces the question bank)

A list of **150–200 popular interview problems**, launched with the first 50 and grown each week. For each problem we store the title, a link to the original platform, and our own content. We never copy problem statements.

Coverage by topic: Arrays & Hashing, Two Pointers, Sliding Window, Stack, Binary Search, Linked List, Recursion & Backtracking, Trees, Heap, Graphs, Greedy, Dynamic Programming, Strings & Bits.

### Problem format (one JSON per problem)

```json
{
  "id": "two-sum",
  "title": "Two Sum",
  "link": "link to the problem on its original platform",
  "topic": "Arrays & Hashing",
  "pattern": "Complement lookup",
  "difficulty": "Easy",
  "summary": "our own 1–2 line description of what is asked",
  "key_points": [
    "hash map of seen values",
    "look up target - x before inserting",
    "O(n) time, O(n) space",
    "handle no pair found"
  ],
  "recall": {
    "pattern_options": ["Complement lookup", "Two pointers", "Prefix sum"],
    "complexity_options": ["O(n)", "O(n log n)", "O(n^2)"]
  },
  "checked": true,
  "updated_at": "2026-11-12"
}
```

### Problems not in the list (custom)

The student pastes the link and title, then writes their own approach in 3 lines. The AI cleans that into key points. This is more reliable than asking the AI to guess a problem from its title. Custom problems are private to that student and marked "not checked by us".

---

## Revision rules

- **Boxes 0–4**, intervals 1 → 3 → 7 → 15 → 30 days.
- **First rating when adding:** Easy = first review in 3 days; Took hints = 1 day; Struggled = 1 day.
- **After each revision:** Remembered = up one box; Partly = same box; Forgot = back to box 0.
- **Daily cap:** 5 revisions by default (student can change it), oldest due first.
- **First-day bulk tick:** spread the due dates over the first 2 weeks, so nobody opens the site to 80 due problems.
- **Never an empty Today page:** if nothing is due, show the one problem closest to being forgotten.
- **Memory status:** In memory = box 2 or higher and not overdue; Fading = box 1 or overdue; Forgotten = box 0 after a fail.

---

## Week-by-week plan

### Week 1: foundation and problem list
- [ ] GitHub repo; move the current DSA Guide into the folder structure from `implementation-plan.md`.
- [x] `llm/client.py`: shared `call_llm()` with Groq → Gemini → OpenRouter fallback, JSON self-fix loop, cache, usage log.
- [x] `db.py` with tables: users, problems, user_problems (box, due date, status), reviews, streaks, settings, reports.
- [x] Sign up / log in (email + hashed password, session cookie).
- [x] `data/problems/*.json`: first 50 problems (2026-11-12: written by Claude because the free AI limit was used up; every file says `reviewed: false` until you read it). New ones: you write title, link, topic, pattern (a stub); `scripts/problems.py fill` fills summary, key points and recall options.
- [~] **Checker agent** verifies key points are correct and short (`problem_check` prompt, runs in `problems.py fill` on another provider; not run on the first 50 yet, they passed code checks only). You read all 50 once yourself.
- [x] `scripts/seed_db.py`: load only checked problems (+ code checks in `scripts/problems.py check`).

**Done when:** a logged-in student can see the 50 problems in the database. ✅ 2026-11-12

### Week 2: add flow, revision engine, Today page
- [x] Onboarding checklist: "Tick everything you've already solved", grouped by topic.
- [x] Add flow: search box → "I solved this" → Easy / Took hints / Struggled.
- [x] Custom problem flow: link + title + 3-line approach → AI key points.
- [x] `services/memory.py` with the rules above (`revision.py` was already the recall quiz).
- [x] Today page: due cards, time estimate, progress bar, "done for today" celebration.
- [x] Tests for intervals, daily cap, bulk spread and the empty-queue rule.

**Done when:** added problems come back on the right days. ✅ 2026-11-12

### Week 3: revise screen, dashboard, reminders
- [x] Revise screen: summary + link + "write your approach in 3–6 lines" + 3-minute timer.
- [x] Prompt `pseudo_check`: compare with `key_points` → `{result: remembered|partly|forgot, hit: [...], missed: [...], tip}`.
- [x] Show hit and missed points as ticks and crosses.
- [x] 30-second recall mode.
- [x] On "Forgot": show the key points, and offer guided mode.
- [x] Memory dashboard: in memory / fading / forgotten counts, weak patterns, streak.
- [~] Daily reminder job (reminder text + hour setting done, shown on the Today card; email sending NOT built, no provider chosen yet): email first (check current free tiers), naming one due problem and the time needed. Student picks the hour.

**Done when:** a student gets a reminder, revises 3 problems in under 10 minutes, and sees the dashboard change.

### Week 4: polish and launch
- [ ] Grow the list to 150+ checked problems.
- [x] "Report a mistake" button on every problem.
- [ ] Run the 5-question checklist from the blueprint on every screen; test on a phone.
- [ ] Weekly progress card (email + on site): revised, remembered %, weakest pattern.
- [ ] Deploy (cheap or free host; check current free tiers).
- [ ] Beta with 20–50 students from your college. Pitch: "Give 10 minutes a day and stop forgetting what you solved."

**Done when:** real students are revising daily.

---

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/login` | Accounts |
| GET | `/api/problems?search=` | Search the problem list |
| POST | `/api/my/problems` | Add a solved problem with a rating |
| POST | `/api/my/problems/bulk` | Onboarding checklist |
| POST | `/api/my/problems/custom` | Add a problem not in the list |
| GET | `/api/today` | Due revisions for today |
| POST | `/api/revise/{id}` | Check pseudocode → update schedule |
| POST | `/api/recall/{id}` | 30-second recall → update schedule |
| GET | `/api/dashboard` | Memory counts, weak patterns, streak |
| PUT | `/api/settings` | Reminder time, daily cap |
| POST | `/api/report/{id}` | Report a mistake |

## Prompts to write (`llm/prompts/`)

| Prompt | Job |
|---|---|
| `key_points_fill` | Summary, key points and recall options from title + pattern |
| `checker` | Verify key points are correct and simple |
| `pseudo_check` | Grade pseudocode against key points |
| `custom_cleanup` | Turn a student's 3-line approach into key points |
| `dsa_steps` | 5 guided steps (already built), used on "Forgot" |

---

## Launch metrics (revision beta)

| Metric | Target |
|---|---|
| Students who add 10+ problems on day one | 60%+ |
| Students back on day 2 | 50%+ |
| 7-day streak | 25%+ |
| Revisions per active student per week | 15+ |
| Reminder → visit rate | 30%+ |
| "Remembered" rate rising from week 1 to week 4 | Yes |

## Risks

- **Adding problems is manual.** No scraping and no official LeetCode API, so students tick problems themselves. If this feels like work, they stop. Keep it under 10 seconds; the browser extension below is the real fix.
- **The AI part is easy to copy.** Our value is the system: remembering what each student solved, what they forgot, and what is due today.

## After the beta

1. Browser extension: a "Save to revise" button on the problem page.
2. WhatsApp or Telegram reminders.
3. Friends: shared streaks and a weekly leaderboard.
4. Guided learning for new problems (map, families, unlocks) from the earlier plan.
5. Code runner (Judge0), then readiness score by company type.
6. Link dream company submissions to patterns; then Aptitude on the same engine.