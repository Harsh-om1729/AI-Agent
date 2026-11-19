# AI Placement Guide: Project ko samjho (Hinglish guide)

> Ye file isliye hai taaki tum (owner) ek jagah pe samajh sako:
> 1. Project **kya** hai
> 2. Andar se **kaise kaam** karta hai (architecture)
> 3. Isko **kaise chalana aur use** karna hai
> 4. Aage **kya-kya add** kar sakte ho
>
> Last updated: 2026-11-17

---

## 1. Project ek line mein

Indian college students ke liye **placement preparation website**.
Abhi sirf **DSA** module ban raha hai. Idea: **"Solve anywhere, revise here"**.
Matlab student LeetCode/GFG pe question solve kare, aur hamari site pe usko **yaad rakhna** (revise karna) seekhe.

**Golden rule:** har screen interactive ho. Student pehle kuch kare → turant feedback mile → chhota reward (XP) mile → progress dikhe.

---

## 2. Big picture (architecture ek nazar mein)

```
 ┌──────────────────────────────┐
 │   Browser (student)          │
 │   web/index.html             │
 │   web/static/*.js  + app.css │  ← plain HTML/JS, koi React nahi
 │   Pyodide (dry run, browser  │
 │   mein hi Python chalata hai)│
 └──────────────┬───────────────┘
                │  fetch("/api/...")  JSON
                ▼
 ┌──────────────────────────────┐
 │   FastAPI server (Python)    │
 │   app/main.py                │
 │   app/routers/*   ← URLs     │
 │   app/services/*  ← logic    │
 │   app/agents/*, app/llm/*    │  ← AI wala kaam
 │   app/rag/*                  │  ← notes mein search
 └───┬───────────┬──────────┬───┘
     │           │          │
     ▼           ▼          ▼
 ┌────────┐ ┌──────────┐ ┌──────────┐
 │ SQLite │ │ AI (LLM) │ │ Judge0   │
 │data/   │ │Groq →    │ │(student  │
 │app.db  │ │Gemini →  │ │ ka code  │
 │        │ │OpenRouter│ │ yahan    │
 └────────┘ └──────────┘ │ chalta)  │
                         └──────────┘
```

**Simple shabdon mein:**
- **Frontend** (browser) = jo student dekhta hai. Buttons dabata hai, JS server ko request bhejta hai.
- **Backend** (FastAPI) = request leta hai, database se data nikalta hai, zarurat ho to AI se poochta hai, jawab JSON mein bhejta hai.
- **Database** (SQLite) = ek single file `data/app.db`. Saare users, XP, notes, revision data yahin.
- **AI** = free tier models. Ek fail ho to agla try hota hai (Groq → Gemini → OpenRouter).
- **Judge0** = bahar ka sandbox. Student ka code **kabhi hamare server pe nahi chalta**.

---

## 3. Folder structure (kaun si cheez kahan hai)

```
placement-guide/
├── run.py                 ← ek command se sab start (venv + install + server)
├── CLAUDE.md              ← rules + current status (AI assistant ke liye)
├── DSA.md                 ← 4-week revision-first plan (source of truth)
├── PLACEMENT_GUIDE.md     ← poora product spec
├── ARCHITECTURE.md        ← ye file
│
├── app/                   ← BACKEND
│   ├── main.py            ← FastAPI app banta hai, saare routers jodte hain
│   ├── config.py          ← .env se keys/settings padhta hai
│   ├── db.py              ← SQLite tables (35 tables) + migrations
│   ├── routers/           ← URL → function  (sirf "darwaza")
│   ├── services/          ← asli logic (XP, revision, notes, sheets...)
│   ├── agents/            ← AI agents (dsa_steps)
│   ├── llm/               ← AI client + prompts
│   │   ├── client.py      ← Groq/Gemini/OpenRouter call, fallback, retry
│   │   └── prompts/       ← har prompt ek .txt + uska checker .py
│   └── rag/               ← embeddings + search (doubt helper)
│
├── web/                   ← FRONTEND
│   ├── index.html         ← ek hi page, andar alag-alag "views"
│   └── static/            ← JS files + app.css + fonts
│
├── data/
│   ├── app.db             ← database
│   ├── problems/*.json    ← 50 DSA problems (summary + key points)
│   ├── syllabus.json      ← guided mode ka syllabus (abhi khaali)
│   └── sample_two_sum.json← demo question
│
├── scripts/               ← ek baar chalane wale tools
│   ├── problems.py        ← problems check / fill / seed
│   ├── pregenerate.py     ← AI se guided questions banana
│   ├── seed_db.py         ← JSON files → database
│   ├── build_index.py     ← RAG index banana
│   └── eval_prompts.py    ← prompts ko real AI pe test karna
│
└── tests/                 ← pytest (150 tests, fake AI + fake Judge0)
```

### Router vs Service (ye farak samajhna zaroori hai)

| Layer | Kaam | Example |
|---|---|---|
| `routers/memory.py` | URL pakadta hai, login check, input check | `POST /api/revise/{id}` |
| `services/memory.py` | Asli dimaag: box badhana, due date nikalna, XP dena | `review(user, problem, result)` |

**Rule:** router patla, service mota. Naya feature = pehle service, phir router, phir JS.

---

## 4. Main features aur unki files

| Feature | Student kya karta hai | Backend | Frontend |
|---|---|---|---|
| 🏠 Home | Aaj ka mission, streak, 7-din chart, level | `services/home.py` | `home.js` |
| 🔁 Revise (main) | Solved problems tick karo, roz 5 revise karo | `services/memory.py`, `routers/memory.py` | `memory.js` |
| ✍️ Write from memory | Approach yaad se likho → AI key points check kare | `pseudo_check` prompt, `services/revise.py` | `revise.js` |
| 📊 Topics (Revise ke andar) | Topic-wise progress, topic pe filter, apna topic banao | `services/memory.py` (`set_topic`, `clean_topic`) | `memory.js` (`paintTopics`) |
| 🧩 Guided mode | Ek question 5 steps mein, games ke saath | `agents/dsa_steps.py`, `services/bank.py` | `app.js`, `questions.js` |
| 💻 Code + Run | CodeMirror editor, Judge0 pe run | `services/judge.py`, `routers/code.py` | `app.js` |
| 🔍 Dry run | Apna Python code step-by-step dekho | koi backend nahi! | `dryrun.js`, `dryrun-worker.js`, `dryrun_tracer.py` |
| 📝 Notes + recall quiz | Har problem pe note, quiz se yaad check | `services/notes.py`, `services/revision.py` | `notes.js` |
| 📒 Notebook | Mistakes log, pattern notes, flash cards | `services/method.py` | `notebook.js` |
| 👩‍🏫 Tutor | Doubt poocho, hint ladder 1→3 | `dsa_tutor` prompt + RAG | `app.js` |
| ⏱️ Study method | 25-min think timer, brute → optimize | `services/method.py` | `method.js` |

---

## 5. Ek request ka safar (example se samjho)

**Student "Two Sum" revise karta hai aur approach likhta hai:**

```
1. Student revise card pe likhta hai: "hashmap mein complement dhoondo..."
2. revise.js  →  POST /api/revise/two-sum   {text: "..."}
3. routers/memory.py  → login check, length check
4. services/memory.py → problem ke key points DB se nikalta hai
5. llm/client.py → prompt "pseudo_check" banata hai, Groq ko bhejta hai
      (Groq fail? → Gemini → OpenRouter)
6. AI ka JSON validator check karta hai. Galat? → error wapas bhejo, retry (max 3)
7. Result: key points hit / missed
8. services/memory.py → box update (remembered ↑ / partly = / forgot → 0)
                       → next due date (1-3-7-15-30 din)
                       → XP de (5/3/1, din mein ek baar)
                       → missed points → missed_points table (Notebook mein dikhenge)
9. JSON wapas browser ko → card pe ✅/❌ + "+5 XP" animation
```

**AI na chale to?** UI bolta hai "khud mark karo" → student key points dekh ke khud tick karta hai. Site kabhi atakti nahi.

---

## 6. Revision engine (dil of the project)

Spaced repetition: jo yaad hai usko door bhejo, jo bhool gaye usko jaldi wapas lao.

```
Box:      0      1      2      3      4
Gap:    1 din  3 din  7 din  15 din 30 din
```

- Pehli baar add: easy laga = box 1, struggle/hint liya = box 0
- Revise kiya: **yaad tha** → box +1, **thoda** → wahi box, **bhool gaya** → box 0
- Roz max 5 (setting se badal sakte), sabse purane pehle
- Status: 🟢 in memory / 🟡 fading / 🔴 forgotten
- Today kabhi khaali nahi: kuch due nahi to "sabse zyada bhoolne wala" dikhao

---

## 7. AI wala hissa (kaise safe rakha hai)

1. **Generate once, serve to all:** AI content ek baar banta hai, check hota hai, DB mein save. Har student ke liye dobara AI call nahi → free limit mein rehte hain.
2. **Checker:** har AI content ko doosra model (alag provider) check karta hai. Plus code checks (hint mein answer leak to nahi?).
3. **Self-fix loop:** JSON galat → error wapas AI ko → max 3 try.
4. **Prompts `.txt` files mein:** `app/llm/prompts/`. Har prompt mein shared rule: *"Very simple words. Max 2–3 lines. Example first."*
5. **Privacy:** password / personal data kabhi AI ko nahi jaata. Sirf problem title + student ka likha approach.
6. **Student ko raw error nahi dikhta:** `client.friendly()` simple message deta hai.

Prompts list: `pseudo_check`, `dsa_steps`, `checker`, `content_builder`, `dsa_tutor`, `teacher_feedback`, `mistake_tip`, `custom_cleanup`, `key_points_fill`, `problem_check`, `doubt_answer`, `pasted_steps`.

---

## 8. Kaise chalana hai (How to run)

### Pehli baar
```bash
cd placement-guide
python3 run.py
```
Ye khud `.venv` banata hai, packages install karta hai, server start karta hai.
Browser mein kholo: **http://localhost:8000** (jo port terminal mein dikhe).

### `.env` file (keys)
Project root mein `.env` banao:
```
GROQ_API_KEY=...
GEMINI_API_KEY=...
OPENROUTER_API_KEY=...
JUDGE0_KEY=...        # abhi nahi hai, Run/Submit ke liye chahiye
```
Keys na ho to bhi site chalti hai: AI wale features friendly message dikhate hain.

### Tests
```bash
.venv/bin/python -m pytest
```
Saare tests fake AI / fake Judge0 use karte hain, to internet ki zarurat nahi.

### Problems database mein daalna
```bash
.venv/bin/python scripts/problems.py check   # JSON files sahi hain?
.venv/bin/python scripts/seed_db.py          # files → database
```

---

## 9. Student isko kaise use karega (user flow)

```
Site kholi
   │
   ├─ Login nahi → Two Sum demo (1 click) → 5 steps + XP → "Sign up & save XP"
   │
   └─ Login hai → Home: "Aaj ka mission"
          │
          ├─ 1. "Jo problems pehle solve ki hain unhe tick karo"  (bulk add)
          ├─ 2. "Aaj 5 problems revise karo"
          │        → yaad se likho / quiz / khud mark
          │        → ✅ / ❌ + XP + next date
          ├─ 3. Notebook: missed points + mistakes dekho
          └─ 4. Teaser: "Kal 3 problems fade ho rahi hain 👀"
```

---

## 10. Naya feature kaise add karein (step by step recipe)

1. **Table chahiye?** → `app/db.py` mein `CREATE TABLE IF NOT EXISTS ...` (purane DB ke liye `MIGRATIONS` mein).
2. **Logic** → `app/services/naya.py` (pure functions, test karna aasan).
3. **URL** → `app/routers/naya.py`, phir `app/main.py` mein `include_router`.
4. **AI chahiye?** → `app/llm/prompts/naya.txt` + `naya.py` (validator). Shared rules apne aap judte hain.
5. **UI** → `web/static/naya.js` + `index.html` mein `<script>`. Design sirf `app.css` ke "paper & pen" style mein.
6. **Test** → `tests/test_naya.py` (fake AI use karo).
7. **Checklist:** 10 sec mein action? 3 line se lamba text to nahi? Feedback + XP hai? Raat 11 baje thaka student samjhega?
8. `CLAUDE.md` ke "Current status" mein ek line likho.

---

## 11. Aage kya add kar sakte ho (ideas)

### 🔥 Jaldi karne wale (DSA.md week 3–4)
- [ ] 50 problems khud padh ke `reviewed: true` karo, `problem_check` AI checker chalao
- [ ] **Email / WhatsApp reminders**: "Aaj 4 problems revise karni hain" (Resend / Brevo free tier)
- [ ] Problems 50 → **150+**
- [ ] **Real phone pe test** (abhi sirf 375px frame mein dekha hai)
- [ ] `JUDGE0_KEY` daal ke Run/Submit real mein test
- [ ] GitHub repo + **deploy** (Render / Railway / Fly.io free) + 10–20 students ka beta

### 🎮 Interactive / maza badhane wale
- [ ] **Hinglish mode**: `config.LANGUAGE=hinglish` already socha hua hai, bas prompts + UI text
- [ ] **Friends leaderboard / college leaderboard** (weekly XP)
- [ ] **Revision duel**: do dost same problem yaad se likhein, kiska zyada key points
- [ ] **Badges**: "7 din streak", "10 problems in memory", "Pattern master: Sliding Window"
- [ ] **Pattern map**: kaun se pattern strong / weak, heatmap ki tarah
- [ ] **Voice revise**: approach bol ke batao (browser speech-to-text), AI check kare
- [ ] **Company mode**: "Amazon ke liye ye 40 problems" → readiness %

### 🧱 Baaki 4 modules (same foundation pe)
- [ ] **Aptitude**: timed quizzes, same XP + revision engine reuse
- [ ] **Core CS** (DBMS, OS, CN, OOPs): flash cards + recall quiz (engine already hai!)
- [ ] **Project Thinker**: student ka project → AI interview questions poochhe
- [ ] **Interview**: mock interview chat (AI interviewer + feedback card)

### 🛠️ Technical improvements
- [ ] SQLite → Postgres jab users 1000+ ho
- [ ] Admin page: reports (`reports` table) dekhna, problems edit karna
- [ ] Analytics: kitne students roz wapas aate hain (DSA.md ke launch metrics)
- [ ] Rate limit / abuse protection deploy se pehle
- [ ] Backup script for `app.db`

---

## 12. Yaad rakhne wale rules (short)

- ❌ LeetCode / GFG / koi site **scrape nahi**. Sirf title + link.
- ❌ Student ka code **apne server pe nahi** chalana (Judge0 ya browser).
- ❌ Personal data AI ko nahi.
- ✅ Har AI content checker se pass ho ke hi student tak.
- ✅ Design sirf "paper and pen" (Looseleaf style). Doosra style mix nahi.
- ✅ Chhote steps: banao → chalao → test karo → phir agla.
