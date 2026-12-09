/* Home page: today's mission, progress report, "what next" vote, and time tracking.
   Uses helpers from app.js: $, api, me, show, startDemo, start, goDsa, goHome, confetti, paintTop. */

const MODULE_NAMES = { aptitude: "🧮 Aptitude", core_cs: "💻 Core CS", interview: "🎤 Interview", project: "🛠️ Project" };

async function loadHome() {
  $("hello").textContent = `Hi ${me.user.name} 👋`;
  $("missionErr").textContent = "";
  try {
    const [p, m, v] = await Promise.all([api("/api/home/progress"), api("/api/dsa/today"), api("/api/home/vote")]);
    if (page !== "home") return;           // student already moved on
    // keep the top bar (streak, level) in sync with the fresh numbers
    Object.assign(me.progress, { xp: p.xp, level: p.level, level_start: p.level_start, next_level_at: p.next_level_at, streak: p.streak, solved: p.solved_total });
    paintTop();
    paintMission(m); paintProgress(p); paintVotes(v);
<<<<<<< HEAD
    loadTip();
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  } catch (e) {
    if (e.status === 401) { me = null; goHome(); }
    else $("missionErr").textContent = "Couldn't load your home page. " + e.message;
  }
}

<<<<<<< HEAD
/* ---------- 💡 mistake tip (made when the same key point was missed 3+ times) ---------- */
async function loadTip() {
  try {
    const { tip } = await api("/api/home/tip");
    $("tipCard").classList.toggle("hidden", !tip);
    if (!tip) return;
    $("tipText").textContent = tip.tip;
    $("tipPractice").textContent = "Practise next: " + tip.practice;
    $("tipDone").onclick = async () => { $("tipCard").classList.add("hidden"); try { await api(`/api/home/tip/${tip.id}/dismiss`, { method: "POST" }); } catch (e) {} };
  } catch (e) { $("tipCard").classList.add("hidden"); }
}

=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
/* ---------- 🎯 today's mission ---------- */
function paintMission(m) {
  $("missionCount").textContent = `${m.done} of ${m.total} done`;
  requestAnimationFrame(() => { $("missionBar").style.width = (m.total ? m.done / m.total * 100 : 0) + "%"; });
  const list = $("missionList"); list.innerHTML = "";
  m.tasks.forEach((t) => {
    const li = document.createElement("li"); if (t.done) li.className = "done";
    const tick = document.createElement("span"); tick.className = "tick" + (t.done ? " done" : ""); tick.textContent = "✓";
    tick.setAttribute("aria-label", t.done ? "Done" : "Not done yet");
    const info = document.createElement("div"); info.className = "t";
<<<<<<< HEAD
    const b = document.createElement("b"); b.textContent = ({ revise: "🔁 Revise: ", revisit: "📅 Revisit: ", recall: "🧠 " }[t.kind] || "✨ ") + t.title;
=======
    const b = document.createElement("b"); b.textContent = (t.kind === "revise" ? "🔁 Revise: " : "✨ ") + t.title;
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    const why = document.createElement("span"); why.className = "muted small"; why.textContent = t.why;
    info.append(b, why);
    const btn = document.createElement("button");
    btn.className = t.done ? "" : "primary"; btn.textContent = t.done ? "Again" : "Start";
    btn.onclick = () => startTask(t, btn);
    li.append(tick, info, btn); list.appendChild(li);
  });
  const old = $("missionCard").querySelector(".done-banner"); if (old) old.remove();
  if (m.all_done) {
    const d = document.createElement("div"); d.className = "done-banner";
    const hasRevise = m.tasks.some(t => t.kind === "revise");
    d.textContent = "🎉 Mission complete! " + (hasRevise ? "Come back tomorrow for a new one." : "Tomorrow you'll revise today's problems.");
    $("missionCard").appendChild(d);
    celebrateOncePerDay();
  }
}

function celebrateOncePerDay() {
  const key = "missionDone:" + new Date().toDateString();
  try { if (localStorage.getItem(key)) return; localStorage.setItem(key, "1"); } catch (e) { /* no storage: still celebrate */ }
  confetti(60);
}

async function startTask(t, btn) {
  $("missionErr").textContent = "";
<<<<<<< HEAD
  if (t.kind === "memory") { location.hash = "#dsa"; return; }                          // memory.js: Today / first-day checklist
  if (t.kind === "recall") { quizAutoStart = true; location.hash = "#guided"; return; }   // notes.js starts the quiz
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  if (t.question_id) { openQuestion(t.question_id, btn); return; }   // our bank: instant, no AI call
  if (t.kind === "new" && !t.demo) { goDsa(); $("problem").focus(); return; }
  if (t.demo || (t.title === "Two Sum" && !t.problem_text)) { startDemo(); return; }
  if (!t.problem_text) { goDsa(); $("problem").value = t.title; $("problem").focus(); return; }
  btn.disabled = true; const label = btn.textContent; btn.textContent = "Thinking… ~20 s";
  try { start(await api("/api/dsa/steps", { method: "POST", body: JSON.stringify({ problem: t.problem_text }) }), t.problem_text); }
  catch (e) { $("missionErr").textContent = e.message; }
  finally { btn.disabled = false; btn.textContent = label; }
}

/* ---------- 📈 progress report ---------- */
function paintProgress(p) {
  const s = p.streak;
  const tiles = [
    [p.today_minutes, "min today"],
    [p.solved_total, `solved · ${p.solved_week} this week`],
    [s.current, s.current === 1 ? "day streak 🔥" : "days streak 🔥"],
    [`Lv ${p.level}`, `${p.next_level_at - p.xp} XP to Lv ${p.level + 1}`],
  ];
  $("tiles").innerHTML = "";
  tiles.forEach(([big, small]) => {
    const d = document.createElement("div"); d.className = "tile";
    const b = document.createElement("b"); b.textContent = big; const sp = document.createElement("span"); sp.textContent = small;
    d.append(b, sp); $("tiles").appendChild(d);
  });
  $("weekMin").textContent = `${p.week_minutes} min this week`;
  paintChart(p.last7);
}

/* Single-series bar chart: one color, today's value labelled, tooltip on hover/tap. */
function paintChart(days) {
  const box = $("chart"); box.innerHTML = "";
  const max = Math.max(10, ...days.map(d => d.minutes));
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", "Minutes practised: " + days.map(d => `${d.label} ${d.minutes}`).join(", "));
  const bars = document.createElement("div"); bars.className = "bars";
  const labels = document.createElement("div"); labels.className = "blabels";
  const tip = document.createElement("div"); tip.className = "tip hidden";
  days.forEach((d, i) => {
    const isToday = i === days.length - 1;
    const col = document.createElement("button"); col.className = "bcol" + (d.minutes ? "" : " zero");
    col.setAttribute("aria-label", `${d.label}: ${d.minutes} minutes, ${d.solved} solved`);
    if (isToday && d.minutes) { const v = document.createElement("span"); v.className = "bval"; v.textContent = d.minutes; col.appendChild(v); }
    const fill = document.createElement("div"); fill.className = "bfill"; fill.style.height = "0";
    col.appendChild(fill); bars.appendChild(col);
    requestAnimationFrame(() => { fill.style.height = (d.minutes / max * 100) + "%"; });
    const tipShow = () => {
      tip.textContent = `${isToday ? "Today" : d.label} · ${d.minutes} min · ${d.solved} solved`;
<<<<<<< HEAD
      tip.classList.remove("hidden");
      const half = tip.offsetWidth / 2, mid = col.offsetLeft + col.offsetWidth / 2;
      tip.style.left = Math.max(half, Math.min(mid, box.clientWidth - half)) + "px";
=======
      tip.style.left = (col.offsetLeft + col.offsetWidth / 2) + "px"; tip.classList.remove("hidden");
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    };
    col.onmouseenter = tipShow; col.onfocus = tipShow; col.onclick = tipShow;
    col.onmouseleave = () => tip.classList.add("hidden"); col.onblur = () => tip.classList.add("hidden");
    const l = document.createElement("span"); l.textContent = isToday ? "Today" : d.label; if (isToday) l.className = "today";
    labels.appendChild(l);
  });
  box.append(tip, bars, labels);
  if (days.every(d => !d.minutes)) {
    const n = document.createElement("p"); n.className = "muted small"; n.style.margin = "8px 0 0";
    n.textContent = "Open a problem and the clock starts by itself.";
    box.appendChild(n);
  }
}

/* ---------- 🗳️ vote for the next module ---------- */
function paintVotes(v) {
  const total = Object.values(v.counts).reduce((a, n) => a + n, 0);
  $("votes").innerHTML = "";
  Object.entries(MODULE_NAMES).forEach(([key, name]) => {
    const b = document.createElement("button"); b.className = "vote" + (v.mine === key ? " mine" : "");
    const fill = document.createElement("span"); fill.className = "fill";
    const lbl = document.createElement("span"); lbl.className = "lbl";
    const a = document.createElement("span"); a.textContent = name;
    const c = document.createElement("span"); c.className = "muted small";
    c.textContent = v.mine ? `${total ? Math.round(v.counts[key] / total * 100) : 0}%` : "";
    lbl.append(a, c); b.append(fill, lbl);
    if (v.mine) requestAnimationFrame(() => { fill.style.width = (total ? v.counts[key] / total * 100 : 0) + "%"; });
    b.onclick = async () => {
      try { paintVotes(await api("/api/home/vote", { method: "POST", body: JSON.stringify({ module: key }) })); floatXP($("votes"), 0, "Thanks! Vote saved ✓", ""); }
      catch (e) { $("missionErr").textContent = e.message; }
    };
    $("votes").appendChild(b);
  });
}

/* ---------- ⏱️ time tracking ----------
   Counts only when: logged in, a problem is open, the tab is visible,
   and the student touched/typed/scrolled in the last 2 minutes. */
let lastActive = Date.now();
["pointerdown", "keydown", "scroll", "touchstart", "mousemove"].forEach(ev =>
  window.addEventListener(ev, () => { lastActive = Date.now(); }, { passive: true }));

setInterval(() => {
  const onProblem = !$("practiceCard").classList.contains("hidden");
  if (!me || !onProblem || document.visibilityState !== "visible" || Date.now() - lastActive > 120000) return;
  api("/api/time/ping", { method: "POST", body: JSON.stringify({ seconds: 30 }) }).catch(() => {});
}, 30000);
