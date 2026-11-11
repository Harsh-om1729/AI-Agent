# AI Placement Guide

A fully guided placement-preparation platform for Indian college students. AI agents take a student from "where I am today" to "ready for my dream company".

> **GOLDEN RULE: never forget this.** This platform is **used by real students**, so everything must be **interactive**. Every screen, feature, doc and AI prompt: the student acts first, gets instant feedback and a small reward, and sees their progress. If something is read-only, text-heavy or has no feedback, redesign it before shipping.
>
> Full merged spec: `PLACEMENT_GUIDE.md`.

**Five areas (final product):** DSA, Aptitude, Project Thinker, Core CS (DBMS, OS, CN, OOPs), Interview.
**Current focus: DSA only.** Build DSA completely, launch it to real students, then add the other modules on the same foundation.

## Read these first
- `docs/dsa-implementation-plan.md`: the 8-week DSA plan. **This is the source of truth for what to build next.**
- `docs/data-sources.md`: where content comes from (no scraping).

## Core rules (every feature must follow)

### 1. Interactive and tempting
- The student does something within 10 seconds on every screen. No walls of text.
- Question first, explanation after. Instant feedback on every answer.
- Small wins all the time: XP, streaks, levels, unlocking the next pattern.
- Visible progress (readiness score, progress bars). End each session with a teaser for tomorrow.

### 2. Up to date and easy to understand
- Simple English (Hinglish option later), short sentences, max 2–3 short lines per explanation, example before theory.
- Every AI prompt must say: "Use very simple words. Max 2–3 short lines per explanation. Give an example first."
- Every AI-made item goes through a checker before students see it. Content rows carry `updated_at`.

### Checklist before finishing any feature
1. Does the student do something in the first 10 seconds?
2. Is any text block longer than 3 lines? Cut or split it.
3. Is there instant feedback and a small reward?
4. Is the content dated and correct?
5. Would a tired student at 11 pm still understand it?

## Data rules
- Do scrape LeetCode, GeeksforGeeks, Glassdoor, LinkedIn or any site it.
- DSA problems: write our own statements (AI + checker); Codeforces official API for tags/ratings/links; other sites = title + link only.
- Every reference solution must pass its test cases before a question is published.

## Technical decisions
- Python + FastAPI backend, plain HTML/JS frontend (React only if really needed), SQLite to start.
- LLMs: free tiers, all via the OpenAI-compatible client. Order: Groq → Gemini → OpenRouter. On failure or rate limit, fall back to the next.
- JSON self-fix loop: if the model's JSON fails validation, send the error back and retry (max 3).
- Generate content once, check it, store it in the DB, serve it to everyone (stay inside free limits).
- Never run student code on our own server; use Judge0 or another sandbox.
- Never send passwords or personal data to LLMs.

## Current status
- **Week 1 done (2026-11-09).** Layout: `app/` (main, config, db, llm/client.py, llm/prompts/dsa_steps.py, agents/, services/ auth+xp, routers/), `web/index.html`, `data/`, `tests/`.
- Run: `python3 run.py` (makes .venv, installs, starts). Tests: `python -m pytest` (90 passing, fake AI provider + fake Judge0 + fake embed).
- Student flow: 1-click Two Sum demo without login → 5 guided steps with XP → "sign up & save your XP" → streak, levels, level-up, teaser. Logged-in students paste any problem.
- 2026-11-09: tested with real Groq + Gemini keys (Gemini default model now gemini-3.5-flash).
- 2026-11-09: solve page has an example box, a code editor (CodeMirror) with Run via Judge0 (`JUDGE0_KEY`, 40 runs/student/day), and an Excalidraw board; code + drawing auto-save per problem (`workspaces` table). Run is untested against real Judge0 (no key yet).
- 2026-11-09: thinking games in every problem: after the 5 steps, "Be the computer" (trace the solution on the example, move by move) and "Build the code" (fill 2-3 blanks; checker makes sure the blanks rebuild solution.code); combo counter for first-try answers; "predict the output" before Run. Both are optional fields in the AI JSON (`trace`, `blanks`).
- 2026-11-10: step 1 of the new order done: Home | DSA nav (bottom bar on phones), light/dark mode, Home = today's mission + progress report (time, 7-day chart, solved, streak, level) + "build next" vote. Frontend split into `web/static/` (app.css, app.js, home.js, theme.js); static files sent with no-cache. Blanks: AI only picks the pieces, server cuts them from solution.code (`build_blanks`), which stopped slow retries.
- 2026-11-10: step 2 built. Question bank: `data/syllabus.json` (6 topics, 50 ideas, LeetCode title+link) → `scripts/pregenerate.py` (AI `question_fill` + proof by running solution vs brute force locally via `services/verify.py` + AI `question_check` reviewer) → `data/questions/*.json` → `scripts/seed_db.py` (+ `fetch_codeforces.py` links). DSA page: "Next up" + topic map with status, Guided mode, Solve in compiler, Run examples / Submit hidden tests (Python, one Judge0 run via `services/judge.py` harness), hint on failure, +20 XP first Accepted. Mission "new" task = next bank question.
- 2026-11-10: desktop layout (≥1000 px, `app.css` bottom): wide grids for Home and DSA, split screen while solving (problem left, sticky code/draw right), logged-out home = hero + live mini question + 3 feature cards. Phones keep the single column. `body[data-view]` is set in `show()`.
- 2026-11-10: step 3 Sheet Tracker done. DSA page has tabs "Questions | Sheet tracker" (`#sheet`, `web/static/sheets.js`, `app/services/sheets.py`, `app/routers/sheets.py`). Our sheet = all 50 syllabus ideas (LeetCode title + link; "Solve here" when our question is ready; solved on our site = Done automatically). My Sheet = student pastes LeetCode links (title made from the link, never fetched). Tick Done (+5 XP once per item, max 10 rewarded ticks/day, counts for streak), 🔁 Revise, one-line note, progress per topic + sheet, search, status/difficulty filters. Tables `sheet_items`, `sheet_progress`.
- 2026-11-10: step 4 Notes + key points + recall quiz done (`app/services/notes.py`, `app/services/revision.py`, `app/routers/notes.py`, `web/static/notes.js`). Solve screen has a 📝 Notes tab next to Code/Draw: 🔑 key points card (pattern, time, space, key points; locked until steps finished or Submit passes, "Peek anyway"), my note per problem + pattern note (simple markdown, autosave). One `notes` table for q:/p:/m:/w: keys, shared with the Sheet tracker. Reopening a question with a note shows "Remember the trick? Show my note". 🧠 Recall quiz card on DSA page (no AI): which pattern / which complexity / which problem was your note for; answers checked on the server; boxes 1-3-7-15-30 days in the `recall` table (replaced the unused `reviews` table); +2 XP per right answer (max 20/day). Home mission adds "Recall quiz: N due".
- 2026-11-10: doubt helper (RAG) done. `app/rag/` (`embed.py`: fastembed `BAAI/bge-small-en-v1.5`, lazy load, rows length 1; `search.py`: numpy dot product over all rows of the `chunks` table, no vector DB). `scripts/build_index.py` makes 3 chunks per checked question (overview / key_points / steps; never hidden tests, brute_code or solution code), also run at the end of `seed_db.py`. Prompt `doubt_answer` (answer only from notes, `found` false if not covered). `POST /api/dsa/ask/{id}` (login, 5-300 chars, 20/day in `doubt_log` by India day, +2 XP first doubt per question, no key = friendly message, LLMError = 502; only title + doubt + notes go to the AI). "Ask a doubt" box under the steps shows the answer card + "From: <best question>". Tested with real Groq on the 2 bank questions and at 375 px. Tests: 75 passing (`tests/test_rag.py` uses a bag-of-words fake embed).
- 2026-11-10: 👩‍🏫 Teacher feedback done. `POST /api/dsa/feedback/{id}` (login, code ≥ 20 chars, any language): AI reads the student's own code + our key points + our solution (to compare only) + the last saved Run/Submit result (from `submissions`; the browser may add the failing test it was shown) → `{verdict: correct|close|rethink, good, missed, next, ask}`. Prompt + checker in `app/llm/prompts/teacher_feedback.py` (`make_validator` rejects code blocks and any copied solution line, so the self-fix loop retries). Shares the 20/day limit with doubts (`doubt_log`), +3 XP first feedback per question, 503 with no key, 502 on LLMError. UI: "👩‍🏫 Teacher feedback" button beside Submit, "Ask the teacher where I went wrong" after a failed run; card shows the think-question first, "what to try" opens on tap. Works without Judge0. Tested with real Groq and at 375 px. Tests: 81 passing (`tests/test_feedback.py`).
- 2026-11-10: My Sheet takes links from more sites: LeetCode, GeeksforGeeks, Striver (takeuforward.org), Codeforces, CodeChef, HackerRank, InterviewBit, Code360 (`sheets.parse_link`, `SITES` table). Title is made from the link text only, the site is never fetched. Link button shows the site name (`siteOf` in `sheets.js`). API count key renamed `not_leetcode` → `not_supported`. Tests: 83 passing.
- 2026-11-10: DSA Progress card on the Sheet tracker (`web/static/tracker.js`, replaces the old one-line progress bar). 3 slides (dots or swipe): ring by Easy/Medium/Hard with done/total (tap a level = filter the list), topics with bars + "focus here" on the weakest (tap = open that topic), last 7 days bar chart + "N waiting to revise" button. Always-on "▶ Next: <problem>" button. Sheet API now returns `week` (7 days of done counts, India days; our sheet also counts questions solved on our site). Checked at 375 px, not yet on a wide screen. Tests: 84 passing.
- 2026-11-10: 🔍 Dry run done (replaced a short-lived "Visualize" tab of ready-made algorithm animations, which the owner did not want). Button next to Run in the code editor, works on the student's OWN Python code for any problem, no login, no key. The code runs in the student's browser with Pyodide in a web worker (`web/static/dryrun-worker.js`, CDN jsdelivr v0.26.4), never on our server. `web/static/dryrun_tracer.py` (sys.settrace) records every step: line, variables, calls + return values, printed text, errors; max 800 steps; an 8 s timeout kills the worker. `web/static/dryrun.js` plays it: code with the current line marked, Back / Next / slider / arrow keys, lists as boxes with index and ↑ pointers (i, j, low, high, mid...), 2-D lists as a grid, dict/set chips, changed values in yellow, a call tree for recursion and backtracking (waiting / here / returned value; tap a call to jump), "Printed so far", crash shown on its line. Python only. First use downloads Python (~15 s), then instant. Tests: `tests/test_dryrun.py` runs the same tracer file with normal Python (90 passing). Checked at 375 px, not yet on a wide screen or a real phone.
- 2026-11-11: whole site redesigned in the "paper and pen" look of Looseleaf (github.com/kevintngo/looseleaf, MIT). **The owner wants only this design: do not mix in another style.** Still plain HTML/JS (Looseleaf itself is React, so we borrow the look, not the components). All of it lives in `web/static/app.css`: desk background, paper cards with grain + shadow, pen-outline buttons (two SVG filters `#ink` / `#ink2` in `index.html` make the lines wobbly; flat buttons set `--ink-d:none`), orange marker = primary, yellow highlighter = selected / `<mark>`, sticky notes (tiles, teaser, feature cards), tape (`.taped`), graph paper (hero, example, memory box, dry run), ruled notebook paper (note boxes), a rubber stamp for level-up. Fonts are served by us from `web/static/fonts/` (Kevin Sans + IBM Plex Mono, licences beside them). Night mode = "night desk" tokens with the same names. The code editor uses one theme coloured by our tokens (no more material-darker). UI fixes in the same pass: DSA tabs line up with the card, clean topic arrows, mission titles wrap on phones, topic slide rows no longer squash, "+XP" text and chart tooltip stay on screen, Esc closes level-up, site icon added. Checked at 390 px and 1400 px, light and night. Tests: 90 passing.
- 2026-11-11: layout clean-up (owner said boxes looked jumbled and did not fill the screen). Nothing is tilted any more (only the level-up stamp). One page width (1280 px) on laptops. Home = hello / 4 number notes in a row / mission + "This week" chart side by side / vote 4 in a row. DSA = streak banner / questions (2/3, stretches) + quiz, paste, recent (1/3); on phones the questions come right after the streak. Sheet tracker = progress card on the left (sticky, `#sheetSide`) + list on the right (`#sheetCard`). Never add Claude co-author lines to commits (owner removed them from GitHub history).
- Run/Submit untested against real Judge0 (no JUDGE0_KEY yet).
- Not yet tested on a real phone (checked at 375 px width in a frame). No GitHub repo yet.

## Next task: new build order (2026-11-10, from `newChange.md`)
See "Plan update" at the top of `docs/dsa-implementation-plan.md`.
Order: ~~1 App shell + Home~~ (done) → ~~2 Question bank + Our Questions + Run/Submit~~ (built; generate remaining topics) → ~~3 Sheet Tracker~~ (done) → ~~4 Notes + recall quiz~~ (done) → **next: generate the rest of the question bank, add JUDGE0_KEY, test with real students** → later: planner drag, Tech News, other modules.

## How to work with the owner
- The owner is a student learning as they build. Explain changes in simple English, step by step.
- Build in small, runnable steps; run and test after each step.
- Keep README.md and PLACEMENT_GUIDE.md updated with how to run the app and the plan checkboxes.
