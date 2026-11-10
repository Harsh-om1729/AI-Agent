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
.venv/bin/python scripts/seed_db.py                    # load checked questions into the app
```
- Ideas live in `data/syllabus.json` (6 topics, 50 questions). Edit titles/ideas there.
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
| `app/llm/prompts/dsa_steps.py` | The teacher prompt. Edit `SYSTEM_PROMPT` to change how the AI teaches |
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
| `web/static/sheets.js` | Sheet tracker: Our sheet / My Sheet, tick Done / Revise, notes, filters, search |
| `web/static/notes.js` | Notes tab (key points + my notes), "remember your note?" prompt, recall quiz card |
| `app/services/notes.py`, `app/services/revision.py`, `app/routers/notes.py` | Notes API `/api/dsa/notes`, recall quiz `/api/dsa/quiz` with spaced boxes (1-3-7-15-30 days) |
| `app/services/sheets.py`, `app/routers/sheets.py` | Sheet API: `/api/dsa/sheets/{ours,mine}`, add pasted LeetCode links, `/api/dsa/progress` (+5 XP first Done, max 10/day) |
| `app/services/judge.py` | Runs a student's Python on all tests in ONE Judge0 run |
| `app/services/verify.py` | Content pipeline only: runs OUR reference code to prove test answers |
| `scripts/` | `pregenerate.py`, `fetch_codeforces.py`, `seed_db.py` |
| `web/static/theme.js` | Light / dark switch (🌙 / ☀️ button) |
| `data/` | Demo problem; `app.db` (the database, created on first run) |
| `tests/` | Automated tests |

## If something breaks

- **"All providers failed"**: check your key in `.env`. A provider may have renamed its
  model; set `GROQ_MODEL` / `GEMINI_MODEL` / `OPENROUTER_MODEL` in `.env`.
- **Slow first answer**: normal; free models can take 10–20 seconds. The same problem
  is instant the second time (it's cached).
- **Want a fresh start?** Stop the app and delete `data/app.db`.
