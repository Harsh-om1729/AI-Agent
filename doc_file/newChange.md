Build the Home screen and DSA page for my web app "AI Placement Guide".One I should fully on my laptop 
Stack: Python FastAPI backend, plain HTML/CSS/JS frontend, SQLite 

DESIGN RULES (apply to every screen)
- Student can tap/do something within 10 seconds.
- No text block longer than 3 short lines. Simple English.
- Instant feedback + small rewards (XP, streak, progress bars).
- Clean, modern, friendly UI: cards, rounded corners, light/dark mode.

1) TOP NAVIGATION (all pages)
- Logo on the left.
- Tabs: Home | DSA | Aptitude | Project | Core CS | Interview.
- On mobile, show these as a bottom tab bar.
- Aptitude, Project, Core CS, Interview = "Coming soon" pages for now.

2) HOME SCREEN
a) Progress Report card
   - Time spent: today / this week (minutes), small bar chart for last 7 days.
   - Questions done: total + per area (DSA, Aptitude, Core CS), and this week.
   - Streak (days) and XP level.
b) Planner card
   - Today's mission: 2 revision questions + 1 new question (from /api/dsa/today), each with a "Start" button and a tick when done.
   - Next 7 days view with planned topics; student can drag a task to another day.
c) Today's Tech News
   - 3–5 cards: title, 2-line summary, "why it matters", 1 quiz question with instant answer, link to the original article, date.
   - Data from GET /api/news/today (use mock JSON for now).

3) DSA PAGE
a) Sheet Tracker
   - Dropdown to pick a sheet: "Striver", "Love Babbar", "My Sheet" (our own).
   - IMPORTANT: for outside sheets store ONLY question title, topic, difficulty and a link to the original problem. Never copy problem statements.
   - Table/list grouped by topic: checkbox (done), title, difficulty tag, status (To do / Done / Revise), "Open on LeetCode" link button, notes icon.
   - Progress bar per topic and per sheet. Filter by status/difficulty, search box.
b) Our Questions (linked with LeetCode)
   - Our own questions organised Topic -> Pattern -> Family.
   - Each question shows our own short statement + a "Practise similar on LeetCode" link.
   - Buttons: "Guided mode" (step-by-step) and "Solve in compiler".
c) Compiler
   - Code editor (CodeMirror), Python first, C++/Java later.
   - "Run" (sample tests) and "Submit" (hidden tests) via Judge0 API. Never run student code on our own server.
   - Show passed/failed per test. On failure show a hint, not the answer.
d) Interactive Notes
   - Per question and per pattern: student writes short notes (markdown).
   - Auto "key points" card: pattern, data structure, time/space complexity.
   - Quick recall quiz from notes: "Which pattern? Which complexity?" with instant feedback.
   - Notes saved per user and shown again during revision.

4) DATA + API (use mock data first, real DB later)
- Tables: users, sheets, sheet_questions(id, sheet, topic, title, difficulty, link), user_progress(user_id, question_id, status, notes, time_spent_sec, updated_at), time_log(user_id, date, minutes), news_cards.
- Endpoints: GET /api/home/progress, GET /api/planner, POST /api/planner, GET /api/news/today, GET /api/dsa/sheets/{name}, POST /api/dsa/progress, GET/POST /api/dsa/notes/{question_id}, POST /api/dsa/run/{id}, POST /api/dsa/submit/{id}.
- Track time spent automatically while a question page is open.

Deliver: folder structure, backend routes with mock data, HTML/CSS/JS pages, and short steps to run it locally.