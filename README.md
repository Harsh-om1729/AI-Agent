# DSA Guide: learn DSA step by step with free AI

Students solve DSA problems through 5 small guided questions
(understand → simple idea → cost → key insight → right tool), earning XP,
keeping a 🔥 streak and levelling up. The AI never just gives the answer.

**Full plan and rules:** [`PLACEMENT_GUIDE.md`](PLACEMENT_GUIDE.md)

## How to run (5 minutes)

1. Install Python 3.10 or newer.
2. (Optional) Copy `.env.example` to `.env` and paste at least one free key:
   - Groq: https://console.groq.com/keys
   - Gemini: https://aistudio.google.com/apikey
   - OpenRouter: https://openrouter.ai/keys

   No key? It still runs in **demo mode** with the Two Sum problem.
   - To make the **▶ Run** button work, also add `JUDGE0_KEY` (free, about 50 runs a day):
     sign up at https://rapidapi.com, open **Judge0 CE**, click **Subscribe** (Basic, free),
     and copy the `X-RapidAPI-Key`. Student code runs there, never on our server.
3. Start the app (one command; the first run installs everything by itself):
   ```
   python3 run.py
   ```
4. Open http://127.0.0.1:8000

`uvicorn app.main:app --reload` (inside `.venv`) and the old `uvicorn app:app` also still work.

## The revision problem list (DSA tab → 🔁 Revise)

"Solve anywhere, revise here." Students tick problems they solved on LeetCode etc., and each one
comes back for a 2-minute check right before they forget it (plan: `DSA.md`).

```
.venv/bin/python scripts/problems.py check     # code checks on every data/problems/*.json (no AI)
.venv/bin/python scripts/problems.py fill      # AI fills new stub files, a second AI checks them
.venv/bin/python scripts/seed_db.py            # load into the app (also loads the guided questions)
```
- One file per problem in `data/problems/`: title, link, topic, pattern, difficulty (you write these),
  then summary, key points and recall options (`fill` writes them). Never copy a problem statement.
- `"reviewed": false` = nobody has read it yet. Read each one once, then set it to `true`.

## Make the guided question bank (optional, on your laptop)

```
.venv/bin/python scripts/pregenerate.py --topic arr   # AI writes + our code proves each question
.venv/bin/python scripts/fetch_codeforces.py           # "practise more" links (official API)
.venv/bin/python scripts/seed_db.py                    # load checked questions into the app
```
- Ideas live in `data/syllabus.json` (empty since 2026-11-12: add your own ideas there).
- Each question is proven: the fast solution and a slow brute force must print the same answer on
  every test. A second AI reviews the steps. Saved to `data/questions/<id>.json`.
- It takes about 2–5 minutes per question (free AI limits). Safe to stop and run again: done
  questions are skipped. Failed ones are in `data/questions/_rejected/` with the reason.
- Topics: `arr`, `tp`, `sw`, `stk`, `bs`, `ll`. Run without `--topic` to make everything.

## Run the tests

```
python -m pytest
```

## Where things are

| Path | What it does |
|---|---|
| `run.py` | One-command start |
| `app/main.py` | Web server entry point |
| `app/llm/client.py` | `call_llm()`: cache, provider fallback, JSON self-fix, usage log |
| `app/llm/prompts/*.txt` | The AI prompts, one file each (`_shared_rules.txt` is added to every one). The `.py` file with the same name fills it in and checks the AI's JSON |
| `app/services/` | Login (`auth.py`), XP / levels / streaks (`xp.py`) |
| `app/routers/` | API endpoints (`/api/auth/*`, `/api/dsa/*`) |
| `app/services/code_runner.py` | Sends student code to Judge0 (sandbox) and returns friendly results |
| `app/routers/code.py` | `/api/code/run` (daily limit per student), save/load code + drawing per problem |
| `app/services/home.py`, `app/routers/home.py` | Home: progress report, today's mission, time tracking, vote |
| `web/index.html` | Page shell: nav (Home / DSA; bottom bar on phones), all sections |
| `web/static/app.css` | All styles. Light + dark colors are tokens at the top |
| `web/static/app.js` | Guided steps, thinking games, code editor + Run, Excalidraw board, login |
| `web/static/home.js` | Home page: mission, progress chart, vote, time tracking |
| `web/static/questions.js` | DSA page: our questions map, Run examples / Submit hidden tests |
| `app/services/bank.py`, `app/routers/questions.py` | Question bank API: map, question, run, submit (+20 XP first Accepted) |
| `app/services/judge.py` | Runs a student's Python on all tests in ONE Judge0 run |
| `app/services/verify.py` | Content pipeline only: runs OUR reference code to prove test answers |
| `scripts/` | `pregenerate.py`, `fetch_codeforces.py`, `seed_db.py`, `eval_prompts.py`, `grade_agreement.py` |
| `web/static/theme.js` | Light / dark switch (🌙 / ☀️ button) |
| `data/` | Demo problem; `app.db` (the database, created on first run) |
| `tests/` | Automated tests |

## If something breaks

- **"All providers failed"**: check your key in `.env`. A provider may have renamed its
  model; set `GROQ_MODEL` / `GEMINI_MODEL` / `OPENROUTER_MODEL` in `.env`.
- **Slow first answer**: normal; free models can take 10–20 seconds. The same problem
  is instant the second time (it's cached).
- **Want a fresh start?** Stop the app and delete `data/app.db`.
# AI-Agent

# DSA Guide: learn DSA step by step with free AI

Students solve DSA problems through 5 small guided questions
(understand → simple idea → cost → key insight → right tool), earning XP,
keeping a 🔥 streak and levelling up. The AI never just gives the answer.

**Full plan and rules:** [`PLACEMENT_GUIDE.md`](PLACEMENT_GUIDE.md)

## How to run (5 minutes)

1. Install Python 3.10 or newer.
2. (Optional) Copy `.env.example` to `.env` and paste at least one free key:
   - Groq: https://console.groq.com/keys
   - Gemini: https://aistudio.google.com/apikey
   - OpenRouter: https://openrouter.ai/keys

   No key? It still runs in **demo mode** with the Two Sum problem.
   - To make the **▶ Run** button work, also add `JUDGE0_KEY` (free, about 50 runs a day):
     sign up at https://rapidapi.com, open **Judge0 CE**, click **Subscribe** (Basic, free),
     and copy the `X-RapidAPI-Key`. Student code runs there, never on our server.
3. Start the app (one command; the first run installs everything by itself):
   ```
   python3 run.py
   ```
4. Open http://127.0.0.1:8000

`uvicorn app.main:app --reload` (inside `.venv`) and the old `uvicorn app:app` also still work.

## Make the question bank (once, on your laptop)

```
.venv/bin/python scripts/pregenerate.py --topic arr   # AI writes + our code proves each question
.venv/bin/python scripts/fetch_codeforces.py           # "practise more" links (official API)
.venv/bin/python scripts/seed_db.py                    # load checked questions into the app (also builds the doubt index)
.venv/bin/python scripts/build_index.py                # rebuild only the doubt-helper index
.venv/bin/python scripts/eval_prompts.py               # after ANY prompt change: run the saved cases in tests/prompts/ with the real AI
.venv/bin/python scripts/grade_agreement.py            # Revise mode vs 3 human graders (goal: 85% agreement)
```
- Ideas live in `data/syllabus.json` (empty since 2026-11-12: add your own ideas there).
- Each question is proven: the fast solution and a slow brute force must print the same answer on
  every test. A second AI reviews the steps. Saved to `data/questions/<id>.json`.
- It takes about 2–5 minutes per question (free AI limits). Safe to stop and run again: done
  questions are skipped. Failed ones are in `data/questions/_rejected/` with the reason.
- **Doubt helper index** (`build_index.py`): cuts every checked question into 3 small notes
  (statement, key points, step explanations), turns them into vectors with a small free local
  model (`BAAI/bge-small-en-v1.5`, downloads ~70 MB the first time) and saves them in the
  `chunks` table. Hidden tests and solution code never go in. Safe to run again.
- Topics: `arr`, `tp`, `sw`, `stk`, `bs`, `ll`. Run without `--topic` to make everything.

## Run the tests

```
python -m pytest
```

## Where things are

| Path | What it does |
|---|---|
| `run.py` | One-command start |
| `app/main.py` | Web server entry point |
| `app/llm/client.py` | `call_llm()`: cache, provider fallback, JSON self-fix, usage log |
| `app/llm/prompts/*.txt` | The AI prompts, one file each (`_shared_rules.txt` is added to every one). The `.py` file with the same name fills it in and checks the AI's JSON |
| `app/services/` | Login (`auth.py`), XP / levels / streaks (`xp.py`) |
| `app/routers/` | API endpoints (`/api/auth/*`, `/api/dsa/*`) |
| `app/services/code_runner.py` | Sends student code to Judge0 (sandbox) and returns friendly results |
| `app/routers/code.py` | `/api/code/run` (daily limit per student), save/load code + drawing per problem |
| `app/services/home.py`, `app/routers/home.py` | Home: progress report, today's mission, time tracking, vote |
| `web/index.html` | Page shell: nav (Home / DSA; bottom bar on phones), all sections |
| `web/static/app.css` | All styles: the "paper and pen" look (borrowed from Looseleaf, MIT). Light + night colors are tokens at the top |
| `web/static/fonts/` | Kevin Sans (hand font) and IBM Plex Mono (code font), with their licences |
| `web/static/app.js` | Guided steps, thinking games, code editor + Run, Excalidraw board, login |
| `web/static/home.js` | Home page: mission, progress chart, vote, time tracking |
| `web/static/questions.js` | DSA page: our questions map, Run examples / Submit hidden tests, "Ask a doubt" box, Teacher feedback card |
| `app/services/bank.py`, `app/routers/questions.py` | Question bank API: map, question, run, submit (+20 XP first Accepted) |
| `web/static/sheets.js` | Sheet tracker: Our sheet / My Sheet, tick Done / Revise, notes, filters, search |
| `web/static/tracker.js` | DSA Progress card on the Sheet tracker: ring by level, topics, last 7 days, "Next" button |
| `web/static/dryrun.js`, `dryrun-worker.js`, `dryrun_tracer.py` | 🔍 Dry run: steps through the student's own Python code in their browser (Pyodide): current line, variables as boxes, recursion call tree |
| `web/static/notes.js` | Notes tab (key points + my notes), "remember your note?" prompt, recall quiz card |
| `app/services/notes.py`, `app/services/revision.py`, `app/routers/notes.py` | Notes API `/api/dsa/notes`, recall quiz `/api/dsa/quiz` with spaced boxes (1-3-7-15-30 days) |
| `app/services/sheets.py`, `app/routers/sheets.py` | Sheet API: `/api/dsa/sheets/{ours,mine}`, add pasted problem links (LeetCode, GFG, Striver, Codeforces, CodeChef, HackerRank, InterviewBit, Code360; title from the link, never fetched), `/api/dsa/progress` (+5 XP first Done, max 10/day) |
| `app/rag/embed.py`, `app/rag/search.py` | Doubt helper (RAG): turn text into vectors (fastembed, local), find the closest notes with numpy |
| `app/llm/prompts/doubt_answer.py` | Doubt prompt: answer ONLY from our notes, 2-3 short lines, never the full code |
| `POST /api/dsa/ask/{id}` (in `app/routers/questions.py`) | Ask a doubt on a question: search → AI → answer + "From: <question>" (20/day, +2 XP first doubt per question) |
| `app/llm/prompts/teacher_feedback.py` | Teacher prompt + checker: feedback on the student's own code, never code or the solution |
| `POST /api/dsa/feedback/{id}` (in `app/routers/questions.py`) | 👩‍🏫 Teacher feedback: verdict, what is right, where it misses, a think-question, what to try (+3 XP first time per question; shares the 20/day limit with doubts) |
| `app/services/judge.py` | Runs a student's Python on all tests in ONE Judge0 run |
| `app/services/verify.py` | Content pipeline only: runs OUR reference code to prove test answers |
| `scripts/` | `pregenerate.py`, `fetch_codeforces.py`, `seed_db.py`, `build_index.py`, `eval_prompts.py` (real-AI prompt tests), `grade_agreement.py` (Revise mode vs human graders) |
| `web/static/theme.js` | Light / dark switch (🌙 / ☀️ button) |
| `data/` | Demo problem; `app.db` (the database, created on first run) |
| `tests/` | Automated tests |

## If something breaks

- **"All providers failed"**: check your key in `.env`. A provider may have renamed its
  model; set `GROQ_MODEL` / `GEMINI_MODEL` / `OPENROUTER_MODEL` in `.env`.
- **Slow first answer**: normal; free models can take 10–20 seconds. The same problem
  is instant the second time (it's cached).
- **Doubt helper says "I don't have notes on this yet" for everything**: run
  `.venv/bin/python scripts/build_index.py` (the index may be empty).
- **Want a fresh start?** Stop the app and delete `data/app.db`.
