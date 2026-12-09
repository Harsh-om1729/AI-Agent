/* DSA Guide: the student's page. Plain JS, no build step.
   Load order: app.js (core, practice, code + draw) -> home.js (home page). */
const $ = (id) => document.getElementById(id);
let me = null;                 // {user, progress} when logged in
let data = null, step = 0, solved = false, usedHint = false, wrongTries = 0, xp = 0;
let results = [];              // per step: {used_hint, wrong_tries}
let pending = null;            // a finished demo waiting to be saved after sign-up
let authMode = "signup", authReturn = "home";

async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, credentials: "same-origin", ...opts });
  let body = {}; try { body = await res.json(); } catch (e) {}
  if (!res.ok) { const err = new Error(typeof body.detail === "string" ? body.detail : "Something went wrong. Try again."); err.status = res.status; throw err; }
  return body;
}
const show = (...ids) => {
  if (ids.includes("practiceCard")) ids.push("workCard");   // code + draw always sit under the problem
<<<<<<< HEAD
  ["homeOut", "homePage", "memPage", "revCard", "dsaPage", "notebookPage", "practiceCard", "workCard", "authCard"].forEach(id => $(id).classList.toggle("hidden", !ids.includes(id)));
  // "Revise | Guided" tabs sit on top of the DSA views
  const tab = ids.includes("dsaPage") ? "dsa" : ids.includes("memPage") ? "rev" : null;
  $("dsaTabs").classList.toggle("hidden", !tab);
  $("tabRev").setAttribute("aria-selected", tab === "rev");
  $("tabBank").setAttribute("aria-selected", tab === "dsa");
=======
  ["homeOut", "homePage", "dsaPage", "practiceCard", "workCard", "authCard"].forEach(id => $(id).classList.toggle("hidden", !ids.includes(id)));
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  // The page layout (wide grids on laptops) depends on which view is open.
  document.body.dataset.view = ids.includes("practiceCard") ? "practice" : ids[0];
};

/* ---------- pages: #home and #dsa ---------- */
let page = "home";
function setNav(p) {
  page = p;
<<<<<<< HEAD
  document.querySelectorAll("[data-page]").forEach(a => a.classList.toggle("on", a.dataset.page === (["sheet", "guided", "revise"].includes(p) ? "dsa" : p)));
  if (location.hash !== "#" + p) history.replaceState(null, "", "#" + p);
}
function route() { ({ "#dsa": goMem, "#revise": goMem, "#guided": goDsa, "#sheet": goSheet, "#notebook": goNotebook }[location.hash] || goHome)(); }
=======
  document.querySelectorAll("[data-page]").forEach(a => a.classList.toggle("on", a.dataset.page === p));
  if (location.hash !== "#" + p) history.replaceState(null, "", "#" + p);
}
function route() { (location.hash === "#dsa" ? goDsa : goHome)(); }
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

/* ---------- top bar + home ---------- */
function paintTop() {
  $("topIn").classList.toggle("hidden", !me); $("topOut").classList.toggle("hidden", !!me);
  if (!me) return;
  const p = me.progress, s = p.streak;
  $("topStreak").textContent = "🔥 " + s.current;
  $("topStreak").classList.toggle("off", !s.practiced_today);
  $("topStreak").title = s.practiced_today ? "Streak safe for today" : "Solve 1 problem today to keep your streak";
  $("topLevel").textContent = "Lv " + p.level;
  $("topBar").style.width = Math.min(100, (p.xp - p.level_start) / (p.next_level_at - p.level_start) * 100) + "%";
}
function goDsa() {
<<<<<<< HEAD
  paintTop(); setNav("guided"); loadBank();   // questions.js: anyone can browse our questions
  ["todayCard", "inputCard", "recentCard", "quizCard"].forEach(id => $(id).classList.toggle("hidden", !me));
  if (me) loadQuizCard();   // notes.js
=======
  paintTop(); setNav("dsa"); loadBank();   // questions.js: anyone can browse our questions
  ["todayCard", "inputCard", "recentCard"].forEach(id => $(id).classList.toggle("hidden", !me));
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  $("dsaPage").classList.toggle("guest", !me);
  if (!me) { show("dsaPage"); return; }
  const p = me.progress, s = p.streak;
  $("hello").textContent = `Hi ${me.user.name} 👋`;
  if (s.practiced_today) { $("todayIc").textContent = "✅"; $("todayTitle").textContent = `Done for today. ${s.current}-day streak is safe.`; $("todaySub").textContent = "Want more XP? Solve one more."; }
  else if (s.current > 0) { $("todayIc").textContent = "🔥"; $("todayTitle").textContent = `Keep your ${s.current}-day streak alive`; $("todaySub").textContent = "Solve 1 problem today."; }
  else { $("todayIc").textContent = "🎯"; $("todayTitle").textContent = "Start a streak today"; $("todaySub").textContent = "1 problem = day 1."; }
  $("solvedCount").textContent = `${p.solved} solved · ${p.xp} XP · ${p.next_level_at - p.xp} XP to Lv ${p.level + 1}`;
  $("recent").innerHTML = "";
  if (!p.recent.length) $("recent").innerHTML = '<li><span class="muted">Nothing yet. Your first problem shows up here.</span><span></span></li>';
  p.recent.forEach(r => { const li = document.createElement("li"); const a = document.createElement("span"); a.textContent = r.title + (r.hints_used ? ` · ${r.hints_used} hint${r.hints_used > 1 ? "s" : ""}` : " · no hints"); const b = document.createElement("span"); b.textContent = "+" + r.xp + " XP"; li.append(a, b); $("recent").appendChild(li); });
  show("dsaPage");
}

function goHome() {
  paintTop(); setNav("home");
  if (!me) { show("homeOut"); return; }
  show("homePage"); loadHome();   // home.js
}

/* ---------- start a problem ---------- */
async function startDemo() { try { start(await api("/api/dsa/demo"), null); } catch (e) { alertErr(e); } }
function alertErr(e) { $("inputErr").textContent = e.message; }

async function makeSteps() {
  const problem = $("problem").value.trim();
  $("inputErr").textContent = "";
  if (problem.length < 10) { $("inputErr").textContent = "Write the full problem first."; return; }
  $("makeBtn").disabled = true; $("status").textContent = "Thinking… (10–20 seconds)";
  try { start(await api("/api/dsa/steps", { method: "POST", body: JSON.stringify({ problem }) }), problem); }
  catch (e) { if (e.status === 401) { me = null; openAuth("login", "home"); } else $("inputErr").textContent = e.message; }
  finally { $("makeBtn").disabled = false; $("status").textContent = ""; }
}

function start(d, problemText) {
  data = d; data.problem_text = problemText; step = 0; xp = 0; results = []; combo = 0;
  phases = buildPhases(data); $("combo").classList.add("hidden");
  $("title").textContent = data.title; $("difficulty").textContent = data.difficulty;
  $("statement").textContent = data.statement;
  $("exIO").textContent = data.example;
  $("exWhy").textContent = data.example_why || ""; $("exWhy").classList.toggle("hidden", !data.example_why);
  $("provider").textContent = data.provider && !String(data.provider).startsWith("demo") ? "Made by: " + data.provider : "";
  paintQuestionExtras(data);   // questions.js
<<<<<<< HEAD
  resetNotes(data);            // notes.js: recall prompt + fresh Notes tab
  startMethod(data);           // method.js: 25-min think timer + the 6 study chips
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  $("xp").textContent = 0;
  $("stepArea").classList.remove("hidden"); $("finishArea").classList.add("hidden");
  setNav("dsa"); show("practiceCard"); render(); window.scrollTo({ top: 0, behavior: "smooth" });
  openWork(data);
<<<<<<< HEAD
  startRevise(data);           // revise.js: solved before? recall the approach first (Revise mode); hides the steps until then
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
}

/* ---------- the step engine ----------
   A "phase" is one dot on the progress bar and one XP reward:
<<<<<<< HEAD
   mcq      = one guided question (the 5 steps)
   brute    = "Brute force first": the slow idea that surely works (right after "Understand")
   optimize = "Optimize": brute force vs best, time then space (after the 5 steps)
   trace    = "Be the computer": several moves running the solution on the example
=======
   mcq    = one guided question (the 5 steps)
   trace  = "Be the computer": several moves running the solution on the example
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
   blanks = "Build the code": fill the key lines of the solution            */
let phases = [], turn = 0, turnDone = false, qHint = false, combo = 0;

function buildPhases(d) {
  const p = d.steps.map(s => ({ kind: "mcq", label: s.label, s }));
<<<<<<< HEAD
  if (d.brute && d.brute.question) p.splice(1, 0, { kind: "brute", label: "🐢 Brute force first" });
  if (d.brute && d.brute.time && d.brute.space && d.solution) p.push({ kind: "optimize", label: "⚡ Optimize time and space" });
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  if (d.trace && d.trace.turns && d.trace.turns.length) p.push({ kind: "trace", label: "🖥️ Be the computer" });
  if (d.blanks && d.blanks.items && d.blanks.items.length) p.push({ kind: "blanks", label: "🧩 Build the code" });
  return p;
}

function drawDots() {
  const total = phases.length + 1; $("dots").innerHTML = "";
  for (let k = 0; k < total; k++) { const d = document.createElement("div"); d.className = "dot" + (k < step ? " done" : k === step ? " on" : ""); $("dots").appendChild(d); }
}

function render() {
  solved = false; usedHint = false; wrongTries = 0; turn = 0; turnDone = false;
  $("feedback").textContent = ""; $("stepErr").textContent = ""; $("hintBtn").disabled = false;
  $("visual").innerHTML = ""; $("nextBtn").textContent = "Next step →";
  drawDots();
  if (step === phases.length) { finish(); return; }
  const ph = phases[step];
  $("stepLabel").textContent = `Step ${step + 1} of ${phases.length + 1}: ${ph.label.toLowerCase()}`;
  if (ph.kind === "mcq") askMcq(ph.s);
<<<<<<< HEAD
  else if (ph.kind === "brute") askBrute();
  else if (ph.kind === "optimize") startOptimize();
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  else if (ph.kind === "trace") startTrace();
  else startBlanks();
}

function floatXP(el, n, text, cls) {
  const r = el.getBoundingClientRect(), f = document.createElement("div");
<<<<<<< HEAD
  f.className = "float" + (cls ? " " + cls : ""); f.textContent = text || "+" + n + " XP"; f.style.left = Math.max(8, Math.min(r.right - 110, innerWidth - 170)) + "px"; f.style.top = Math.max(8, r.top) + "px";
=======
  f.className = "float" + (cls ? " " + cls : ""); f.textContent = text || "+" + n + " XP"; f.style.left = (r.right - 110) + "px"; f.style.top = (r.top) + "px";
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  document.body.appendChild(f); setTimeout(() => f.remove(), 950);
}

/* One question with 3 options. onRight(button) runs when the student gets it. */
function ask(question, options, answer, wrongMsg, onRight) {
  qHint = false; let firstTry = true, done = false;
  $("question").textContent = question;
  $("options").innerHTML = "";
  options.forEach((text, k) => {
    const b = document.createElement("button"); b.className = "opt"; b.textContent = text;
    b.onclick = () => {
      if (done || b.disabled) return;
      $("stepErr").textContent = "";
      if (k === answer) { done = true; b.className = "opt ok"; bumpCombo(firstTry && !qHint, b); onRight(b); }
      else {
        b.className = "opt no"; b.disabled = true; wrongTries++; firstTry = false; bumpCombo(false);
<<<<<<< HEAD
        const why = Array.isArray(wrongMsg) ? (wrongMsg[k] || "") : wrongMsg;     // a reason for THIS option when we have one
        $("feedback").style.color = "var(--no)"; $("feedback").textContent = "Not quite. " + why + " Try again.";
=======
        $("feedback").style.color = "var(--no)"; $("feedback").textContent = "Not quite. " + wrongMsg + " Try again.";
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
      }
    };
    $("options").appendChild(b);
  });
}

function phaseWon(btn, msg) {
  solved = true; $("hintBtn").disabled = true;
  const got = usedHint ? 5 : 10; xp += got; $("xp").textContent = xp; floatXP(btn, got);
  results.push({ used_hint: usedHint, wrong_tries: wrongTries });
  $("feedback").style.color = "var(--ok)"; $("feedback").textContent = msg;
}

function bumpCombo(clean, el) {
  combo = clean ? combo + 1 : 0;
  $("combo").classList.toggle("hidden", combo < 2);
  if (combo >= 2) { $("combo").textContent = "🔥 x" + combo; $("combo").style.animation = "none"; void $("combo").offsetWidth; $("combo").style.animation = ""; }
  if (el && combo >= 3) setTimeout(() => floatXP(el, 0, `🔥 ${combo} in a row!`, "fire"), 250);
}

function askMcq(s) {
<<<<<<< HEAD
  ask(s.question, s.options, s.answer, s.wrong_by || s.wrong, (b) => {
    phaseWon(b, "Correct! " + s.explain);
    if (s.stage === "brute_force" || s.label === "Brute force first") {   // the brute-force step of the 5
      markMethod("brute");
      if (data.brute && data.brute.time) $("visual").appendChild(bruteCard(data.brute));
    }
  });
}

/* 🐢 Brute force first: the slow idea that surely works */
function askBrute() {
  const b = data.brute;
  ask(b.question, b.options, b.answer, b.wrong, (btn) => {
    phaseWon(btn, "Correct! " + b.explain);
    $("visual").appendChild(bruteCard(b)); markMethod("brute");   // method.js
  });
}

/* ⚡ Optimize: compare the brute force with the best solution (time, then space) */
function startOptimize() { METHOD.opt = optimizeTurns(data); optimizeTurn(); }
function optimizeTurn() {
  const t = METHOD.opt[turn];
  turnDone = false; $("feedback").textContent = ""; $("nextBtn").textContent = "Next step →";
  $("stepLabel").textContent = `Step ${step + 1} of ${phases.length + 1}: optimize · ${turn === 0 ? "time" : "space"}`;
  ask(t.question, t.options, t.answer, "Compare it with the brute force.", (b) => {
    if (turn === METHOD.opt.length - 1) {
      phaseWon(b, "✓ " + t.explain + " You made it faster!");
      $("visual").innerHTML = ""; $("visual").appendChild(ladderCard(data)); markMethod("optimize");
    } else { turnDone = true; $("nextBtn").textContent = "Next →"; $("feedback").style.color = "var(--ok)"; $("feedback").textContent = "✓ " + t.explain; }
  });
=======
  ask(s.question, s.options, s.answer, s.wrong, (b) => phaseWon(b, "Correct! " + s.explain));
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
}

/* 🖥️ Be the computer */
function startTrace() {
  const T = data.trace;
  $("visual").innerHTML = `<p class="muted small" style="margin:0"></p><div class="mem"><div class="label">Computer's memory</div><div id="mem"></div></div><ol class="tlog" id="tlog"></ol>`;
  $("visual").querySelector("p").textContent = (T.intro || "Run the solution on the example.") + " You are the computer now.";
  traceTurn();
}
function traceTurn() {
  const turns = data.trace.turns, t = turns[turn];
  turnDone = false; $("feedback").textContent = ""; $("nextBtn").textContent = "Next step →";
  $("stepLabel").textContent = `Step ${step + 1} of ${phases.length + 1}: be the computer · move ${turn + 1} of ${turns.length}`;
  $("mem").textContent = t.state; $("mem").parentElement.style.animation = "none"; void $("mem").offsetWidth; $("mem").parentElement.style.animation = "";
  ask(t.question, t.options, t.answer, "Look at the memory box above.", (b) => {
    const li = document.createElement("li"); li.textContent = t.state + "  →  "; const bold = document.createElement("b"); bold.textContent = t.options[t.answer]; li.appendChild(bold); $("tlog").appendChild(li);
    if (turn === turns.length - 1) phaseWon(b, "✓ " + t.explain + " You ran the whole algorithm yourself!");
    else { turnDone = true; $("nextBtn").textContent = "Next move →"; $("feedback").style.color = "var(--ok)"; $("feedback").textContent = "✓ " + t.explain; }
  });
}

/* 🧩 Build the code */
function startBlanks() {
  const pre = document.createElement("pre"); pre.className = "bcode";
  data.blanks.code.split(/\[\[(\d+)\]\]/).forEach((part, k) => {
    if (k % 2 === 0) pre.appendChild(document.createTextNode(part));
    else { const sp = document.createElement("span"); sp.className = "blank"; sp.id = "blank" + part; sp.textContent = " " + part + " ? "; pre.appendChild(sp); }
  });
  $("visual").appendChild(pre);
  blankTurn();
}
function blankTurn() {
  const items = data.blanks.items, it = items[turn], sp = $("blank" + (turn + 1));
  turnDone = false; $("feedback").textContent = ""; $("nextBtn").textContent = "Next step →";
  $("stepLabel").textContent = `Step ${step + 1} of ${phases.length + 1}: build the code · blank ${turn + 1} of ${items.length}`;
  if (sp) sp.classList.add("on");
  ask(`Which code goes in blank ${turn + 1}?`, it.options, it.answer, "Think about what this line must do.", (b) => {
    if (sp) { sp.textContent = it.options[it.answer]; sp.className = "blank ok"; }
    if (turn === items.length - 1) phaseWon(b, "✓ You wrote the full solution yourself!");
    else { turnDone = true; $("nextBtn").textContent = "Next blank →"; $("feedback").style.color = "var(--ok)"; $("feedback").textContent = "✓ Right!"; }
  });
}

function showHint() {
  if (solved || turnDone) return;
  const ph = phases[step];
  const hint = ph.kind === "mcq" ? ph.s.hint
<<<<<<< HEAD
    : ph.kind === "brute" ? data.brute.hint
    : ph.kind === "optimize" ? METHOD.opt[turn].hint
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    : ph.kind === "trace" ? (data.trace.turns[turn].hint || "Look at the memory box.")
    : (data.blanks.items[turn].hint || "Think about what this line must do.");
  usedHint = true; qHint = true;
  $("feedback").style.color = "var(--muted)"; $("feedback").textContent = "💡 " + hint;
}
function nextStep() {
  const ph = phases[step];
<<<<<<< HEAD
  if (turnDone && !solved) { turn++; ({ trace: traceTurn, blanks: blankTurn, optimize: optimizeTurn })[ph.kind](); return; }
=======
  if (turnDone && !solved) { turn++; ph.kind === "trace" ? traceTurn() : blankTurn(); return; }
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  if (!solved) { $("stepErr").textContent = "Pick the right answer first, or use a hint."; return; }
  step++; render();
}

/* ---------- finish: reward, save, teaser ---------- */
<<<<<<< HEAD
function attemptBody() { return { title: data.title, difficulty: data.difficulty, problem_text: data.problem_text, question_id: data.question_id || null, problem_key: problemKey(data), steps: results }; }

function finish() {
  $("stepArea").classList.add("hidden");
  data.done_now = true;   // unlocks the key points card in Notes
=======
function attemptBody() { return { title: data.title, difficulty: data.difficulty, problem_text: data.problem_text, question_id: data.question_id || null, steps: results }; }

function finish() {
  $("stepArea").classList.add("hidden");
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  const hints = results.filter(r => r.used_hint).length, wrong = results.reduce((a, r) => a + r.wrong_tries, 0);
  const s = data.solution;
  const box = $("finishArea"); box.classList.remove("hidden");
  box.innerHTML = `
    <div class="win"><div class="label">Problem solved</div><div class="num" id="winNum">+0</div><div class="muted">XP earned</div>
      <div class="stats"><div><b>${results.length}/${phases.length}</b>steps</div><div><b>${hints}</b>hints</div><div><b>${wrong}</b>wrong tries</div></div></div>
    <div id="saveSlot"></div>
<<<<<<< HEAD
    <div id="afterSlot"></div>
    <div class="lockbox" id="codeLock">🔒 <b>The full solution is locked.</b> It opens after 25 min of thinking (<span id="lockLeft"></span> left) or when your code is Accepted. Write it yourself first!</div>
    <details class="code hidden" id="codeDetails"><summary>See the full solution (${esc(s.time)} time, ${esc(s.space)} space)</summary><pre></pre><pre></pre></details>
    <div class="teaser">${data.teaser ? "🔓 " + esc(data.teaser) + "<br>" : ""}${data.question_id ? "💻 Now write it yourself: <b>Solve in compiler</b> and 🚀 Submit for +20 XP." : data.title === "Two Sum" ? "🔓 Next up: <b>the trick behind 3Sum</b>. Same complement idea, one level harder." : "🔥 Come back tomorrow and solve 1 more to grow your streak."}</div>
    <div class="row" style="margin-top:16px">${data.question_id ? '<button class="primary" id="codeItBtn">💻 Write the code →</button>' : ""}<button class="${data.question_id ? "" : "primary"}" id="againBtn">${data.next ? "Next: " + esc(data.next.title) + " →" : me ? "Next problem →" : "Try it with your own problem →"}</button></div>`;
  const pres = box.querySelectorAll("pre"); pres[0].textContent = s.code; pres[1].textContent = "Dry run:\n" + s.dry_run;
  countUp($("winNum"), xp);
  refreshLocks(); tickThink();   // method.js: lock or open the solution
=======
    <details class="code"><summary>See the full code you built (${esc(s.time)} time, ${esc(s.space)} space)</summary><pre></pre><pre></pre></details>
    <div class="teaser">${data.question_id ? "💻 Now write it yourself: <b>Solve in compiler</b> and 🚀 Submit for +20 XP." : data.title === "Two Sum" ? "🔓 Next up: <b>the trick behind 3Sum</b>. Same complement idea, one level harder." : "🔥 Come back tomorrow and solve 1 more to grow your streak."}</div>
    <div class="row" style="margin-top:16px">${data.question_id ? '<button class="primary" id="codeItBtn">💻 Write the code →</button>' : ""}<button class="${data.question_id ? "" : "primary"}" id="againBtn">${data.next ? "Next: " + esc(data.next.title) + " →" : me ? "Next problem →" : "Try it with your own problem →"}</button></div>`;
  const pres = box.querySelectorAll("pre"); pres[0].textContent = s.code; pres[1].textContent = "Dry run:\n" + s.dry_run;
  countUp($("winNum"), xp);
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  $("againBtn").onclick = () => { if (data.next) openQuestion(data.next.id); else if (me) { goDsa(); $("problem").focus(); } else openAuth("signup", "save"); };
  if ($("codeItBtn")) $("codeItBtn").onclick = toCompiler;
  confetti(40);
  if (me) saveAttempt(attemptBody());
  else {
    pending = attemptBody();
    $("saveSlot").innerHTML = `<div class="savebox"><b>Save your ${xp} XP and start a 🔥 streak</b><div class="muted small">Free account, 20 seconds. Then paste any problem you're stuck on.</div><div class="row" style="margin-top:10px"><button class="primary" id="saveSignup">Sign up &amp; save</button><button class="link" id="saveLogin">I have an account</button></div></div>`;
    $("saveSignup").onclick = () => openAuth("signup", "save"); $("saveLogin").onclick = () => openAuth("login", "save");
  }
}
function esc(t) { return String(t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

async function saveAttempt(body) {
  const slot = $("saveSlot");
  try {
    const r = await api("/api/dsa/attempt", { method: "POST", body: JSON.stringify(body) });
    me.progress = r.progress; paintTop();
    const s = r.progress.streak, p = r.progress;
    if (slot) slot.innerHTML = `<div class="saved">✓ Saved. ${r.streak_grew ? `🔥 Streak is now <b>${s.current} day${s.current > 1 ? "s" : ""}</b>.` : `🔥 ${s.current}-day streak.`} Level ${p.level}: ${p.next_level_at - p.xp} XP to the next level.</div>`;
<<<<<<< HEAD
    if (r.revisit && slot) {
      const v = r.revisit, d = document.createElement("div"); d.className = "saved";
      d.textContent = v.mastered ? "🏆 All 3 revisits done. You've mastered this one!" : `📅 Revisit ${v.stage} of 3 done ✓ Next one: ${new Date(v.next_on + "T00:00").toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short" })}.`;
      slot.appendChild(d); if (v.mastered) confetti(60);
    }
    const after = $("afterSlot");   // method.js: log the mistake, plan a revisit
    if (after && !after.childElementCount && data) {
      const wrong = body.steps.reduce((a, x) => a + (x.wrong_tries || 0), 0), hints = body.steps.filter(x => x.used_hint).length;
      if (wrong) after.appendChild(mistakeBox(data, `❌ ${wrong} wrong tr${wrong === 1 ? "y" : "ies"}. What tripped you? (1 line, goes to your Notebook)`));
      if (!r.revisit) after.appendChild(revisitBox(data, wrong, hints));
    }
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    if (r.leveled_up) setTimeout(() => levelUp(p.level), 700);
  } catch (e) {
    if (e.status === 401) { me = null; pending = body; paintTop(); openAuth("login", "save"); }
    else if (slot) slot.innerHTML = `<p class="err">Couldn't save: ${esc(e.message)}</p>`;
  }
}

function countUp(el, n) { const t0 = performance.now(), d = 700; const tick = (t) => { const k = Math.min(1, (t - t0) / d); el.textContent = "+" + Math.round(n * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
function confetti(n) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
<<<<<<< HEAD
  const cols = ["#e8483a", "#f59a2f", "#fbd63a", "#5db85c", "#4aa8e8", "#8f6fd6"];   // paper bits
  for (let i = 0; i < n; i++) { const c = document.createElement("div"); c.className = "confetti"; c.style.left = Math.random() * 100 + "vw"; c.style.background = cols[i % cols.length]; c.style.animationDuration = (1.4 + Math.random() * 1.4) + "s"; c.style.animationDelay = Math.random() * .3 + "s"; document.body.appendChild(c); setTimeout(() => c.remove(), 3200); }
=======
  const cols = ["#2f6fd6", "#c77700", "#23803a", "#e8590c", "#7a5cd6"];
  for (let i = 0; i < n; i++) { const c = document.createElement("div"); c.className = "confetti"; c.style.left = Math.random() * 100 + "vw"; c.style.background = cols[i % 5]; c.style.animationDuration = (1.4 + Math.random() * 1.4) + "s"; c.style.animationDelay = Math.random() * .3 + "s"; document.body.appendChild(c); setTimeout(() => c.remove(), 3200); }
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
}
function levelUp(level) {
  confetti(80);
  const o = document.createElement("div"); o.className = "overlay";
  o.innerHTML = `<div class="levelup" role="dialog" aria-modal="true"><div class="label">Level up!</div><div class="n">${level}</div><p>You reached <b>Level ${level}</b>. Keep going.</p><button class="primary">Continue</button></div>`;
  document.body.appendChild(o); const b = o.querySelector("button"); b.focus(); b.onclick = () => o.remove(); o.onclick = (e) => { if (e.target === o) o.remove(); };
<<<<<<< HEAD
  o.onkeydown = (e) => { if (e.key === "Escape") o.remove(); };
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
}

/* ---------- code + draw workspace ---------- */
const STARTERS = {
  python: "import sys\n\ndef main():\n    data = sys.stdin.read().split()\n    # your code here\n    print(data)\n\nmain()\n",
  cpp: "#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    // read with cin, print with cout\n    \n    return 0;\n}\n",
  java: "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        // your code here\n    }\n}\n",
  javascript: "const input = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/);\n// your code here\nconsole.log(input);\n",
};
const MODES = { python: "python", cpp: "text/x-c++src", java: "text/x-java", javascript: "javascript" };
const EXCALIDRAW = "https://unpkg.com/@excalidraw/excalidraw@0.17.6/dist/";
let editor = null, mute = false, saveTimer = null;
let work = { key: null, title: "", loaded: false };
let drawing = { elements: [] }, drawDirty = false, drawRoot = null, drawLoading = null, drawSig = "";

function initEditor() {
  if (editor || !window.CodeMirror) return;  // no CDN? the plain textarea still works
  editor = CodeMirror.fromTextArea($("codeArea"), {
<<<<<<< HEAD
        lineNumbers: true, indentUnit: 4, tabSize: 4, matchBrackets: true, autoCloseBrackets: true, mode: "python",
=======
    theme: isDark() ? "material-darker" : "default",
    lineNumbers: true, indentUnit: 4, tabSize: 4, matchBrackets: true, autoCloseBrackets: true, mode: "python",
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    extraKeys: { Tab: (cm) => cm.somethingSelected() ? cm.indentSelection("add") : cm.replaceSelection("    ") },
  });
  editor.on("change", () => { if (!mute) scheduleSave(); });
}
const getCode = () => editor ? editor.getValue() : $("codeArea").value;
function setCode(t) { mute = true; if (editor) editor.setValue(t); else $("codeArea").value = t; mute = false; }
function setLang(l) { $("lang").value = l; if (editor) editor.setOption("mode", MODES[l]); }

function problemKey(d) {
  const slug = (d.title || "problem").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "problem";
  let h = 5381; const s = d.statement || "";
  for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
  return slug + "-" + h.toString(36);
}

async function openWork(d) {
  initEditor();
  const key = problemKey(d);
  work = { key, title: d.title, loaded: false };
  clearTimeout(saveTimer); drawDirty = false;
  setLang("python"); setCode(STARTERS.python);
  $("stdin").value = d.sample_input || "";
  $("inFmt").textContent = d.input_format ? "Input: " + d.input_format : "";
  $("runOut").innerHTML = ""; $("runsLeft").textContent = ""; $("predict").value = "";
  $("saveState").textContent = me ? "" : "Log in to save your code";
  drawing = { elements: [] };
  if (me) {
    try {
      const w = await api(`/api/code/work/${key}`);
      if (work.key !== key) return;            // student already opened another problem
      if (w.found) {
        if (w.language) setLang(w.language);
        if (w.code != null) setCode(w.code);
        if (w.drawing && Array.isArray(w.drawing.elements)) drawing = w.drawing;
        $("saveState").textContent = "✓ Your saved work is back";
      }
    } catch (e) { /* not fatal: start fresh */ }
  }
  work.loaded = true;
  if (drawRoot) mountDraw();
}

function scheduleSave() {
  if (!work.loaded) return;
  if (!me) { $("saveState").textContent = "Log in to save your code"; return; }
  $("saveState").textContent = "Saving…";
  clearTimeout(saveTimer); saveTimer = setTimeout(saveNow, 1200);
}
async function saveNow() {
  const body = { title: work.title, language: $("lang").value, code: getCode() };
  if (drawDirty) { body.drawing = drawing; drawDirty = false; }
  try { await api(`/api/code/work/${work.key}`, { method: "PUT", body: JSON.stringify(body) }); $("saveState").textContent = "✓ Saved"; }
  catch (e) { $("saveState").textContent = e.status === 401 ? "Log in to save your code" : "Couldn't save: " + e.message; if (body.drawing) drawDirty = true; }
}

function changeLang() {
  const old = Object.keys(STARTERS).find(l => STARTERS[l].trim() === getCode().trim());
  const l = $("lang").value; setLang(l);
  if (old || !getCode().trim()) setCode(STARTERS[l]);   // only swap the template if they haven't typed yet
  scheduleSave();
}

const norm = (t) => String(t).trim().split(/\s+/).join(" ");
function outBlock(label, text) { const w = document.createElement("div"); const p = document.createElement("p"); p.className = "label"; p.textContent = label; const pre = document.createElement("pre"); pre.textContent = text; w.append(p, pre); return w; }
function runHint() { $("runOut").innerHTML = ""; }

async function runCode() {
  const out = $("runOut"); out.innerHTML = "";
  if (!me) {
    out.innerHTML = `<div class="savebox"><b>Sign up free to run your code</b><div class="muted small">Your code stays right here.</div><div class="row" style="margin-top:10px"><button class="primary" id="runSignup">Sign up</button><button class="link" id="runLogin">I have an account</button></div></div>`;
    $("runSignup").onclick = () => openAuth("signup", "work"); $("runLogin").onclick = () => openAuth("login", "work");
    return;
  }
  const stdin = $("stdin").value;
  $("runBtn").disabled = true; $("runBtn").textContent = "Running…";
  try {
    const r = await api("/api/code/run", { method: "POST", body: JSON.stringify({ language: $("lang").value, code: getCode(), stdin }) });
    const st = document.createElement("div"); st.className = "runstat " + (r.ok ? "ok" : "no");
    st.textContent = (r.ok ? "✓ " : "✗ ") + r.status + (r.time ? ` · ${r.time}s` : "");
    out.appendChild(st);
    if (r.compile_output) out.appendChild(outBlock("Compiler says", r.compile_output));
    if (r.stdout || r.ok) out.appendChild(outBlock("Your output", r.stdout || "(nothing printed)"));
    if (r.stderr) out.appendChild(outBlock("Error", r.stderr));
    if (r.ok && data && data.sample_output && norm(stdin) === norm(data.sample_input || "")) {
      const m = document.createElement("div");
      if (norm(r.stdout) === norm(data.sample_output)) { m.className = "match ok"; m.textContent = "🎉 Matches the example output! Now try your own tricky input."; confetti(20); }
      else { m.className = "match no"; m.textContent = `Not yet. Expected "${data.sample_output.trim()}". Compare it with your output.`; }
      out.appendChild(m);
    }
    const guess = $("predict").value.trim();
    if (r.ok && guess) {
      const m = document.createElement("div");
      if (norm(guess) === norm(r.stdout)) { m.className = "match ok"; m.textContent = "🧠 You predicted it right! You really understand your code."; }
      else { m.className = "match no"; m.textContent = `🧠 You guessed "${guess}" but it printed "${r.stdout.trim()}". Which line surprised you?`; }
      out.appendChild(m);
    }
    $("runsLeft").textContent = `${r.runs_left} runs left today`;
  } catch (e) {
    if (e.status === 401) { me = null; paintTop(); openAuth("login", "work"); }
    else { const p = document.createElement("p"); p.className = "err"; p.textContent = e.message; out.appendChild(p); }
  } finally { $("runBtn").disabled = false; $("runBtn").textContent = "▶ Run"; }
}

function setWorkTab(t) {
  $("wtCode").setAttribute("aria-selected", t === "code"); $("wtDraw").setAttribute("aria-selected", t === "draw");
<<<<<<< HEAD
  $("wtNotes").setAttribute("aria-selected", t === "notes");
  $("codePane").classList.toggle("hidden", t !== "code"); $("drawPane").classList.toggle("hidden", t !== "draw");
  $("notesPane").classList.toggle("hidden", t !== "notes");
  if (t === "notes") paintNotes();   // notes.js
=======
  $("codePane").classList.toggle("hidden", t !== "code"); $("drawPane").classList.toggle("hidden", t !== "draw");
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  if (t === "code" && editor) editor.refresh();
  if (t === "draw") openDraw();
}
function loadScript(src) { return new Promise((ok, bad) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = () => bad(new Error(src)); document.head.appendChild(s); }); }
async function openDraw() {
  if (drawRoot) return;
  $("drawHost").textContent = "Loading the drawing board…";
  try {
    if (!drawLoading) {
      window.EXCALIDRAW_ASSET_PATH = EXCALIDRAW;
      drawLoading = (async () => {
        await loadScript("https://unpkg.com/react@18.2.0/umd/react.production.min.js");
        await loadScript("https://unpkg.com/react-dom@18.2.0/umd/react-dom.production.min.js");
        await loadScript(EXCALIDRAW + "excalidraw.production.min.js");
      })();
    }
    await drawLoading;
    $("drawHost").textContent = ""; $("drawHost").classList.add("mounted");
    drawRoot = ReactDOM.createRoot($("drawHost"));
    mountDraw();
  } catch (e) {
    drawLoading = null;
    $("drawHost").innerHTML = '<div style="text-align:center">Couldn\'t load the drawing board.<br><button id="drawRetry" style="margin-top:8px">Try again</button></div>';
    $("drawRetry").onclick = openDraw;
  }
}
const sigOf = (els) => els.length + ":" + els.reduce((a, e) => a + (e.version || 0), 0);
function mountDraw() {
  drawSig = sigOf(drawing.elements);
  drawRoot.render(React.createElement(ExcalidrawLib.Excalidraw, {
    key: work.key,                               // new problem -> fresh board
<<<<<<< HEAD
    initialData: { elements: drawing.elements, appState: { viewBackgroundColor: "#fbf8f1" }, scrollToContent: true },
=======
    initialData: { elements: drawing.elements, appState: { viewBackgroundColor: "#ffffff" }, scrollToContent: true },
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    onChange: (els) => {
      const live = els.filter(e => !e.isDeleted).map(e => ({ ...e }));
      const sig = sigOf(live); if (sig === drawSig) return;   // only pointer moves, nothing drawn
      drawSig = sig; drawing = { elements: live }; drawDirty = true; scheduleSave();
    },
    theme: isDark() ? "dark" : "light",
    UIOptions: { canvasActions: { loadScene: false, saveToActiveFile: false } },
  }));
}

/* ---------- auth ---------- */
function openAuth(mode, ret) { authReturn = ret; setAuthMode(mode); $("authErr").textContent = ""; show("authCard"); (mode === "signup" ? $("fName") : $("fEmail")).focus(); }
function setAuthMode(mode) {
  authMode = mode;
  $("tabSignup").setAttribute("aria-selected", mode === "signup"); $("tabLogin").setAttribute("aria-selected", mode === "login");
  $("fName").classList.toggle("hidden", mode !== "signup");
  $("fPass").autocomplete = mode === "signup" ? "new-password" : "current-password";
  $("authBtn").textContent = mode === "signup" ? (pending ? `Create account & save ${pending.steps.reduce((a, s) => a + (s.used_hint ? 5 : 10), 0)} XP` : "Create account") : (pending ? "Log in & save XP" : "Log in");
}
async function submitAuth(e) {
  e.preventDefault(); $("authErr").textContent = "";
  const body = { email: $("fEmail").value, password: $("fPass").value };
  if (authMode === "signup") body.name = $("fName").value;
  $("authBtn").disabled = true;
  try {
    me = await api(`/api/auth/${authMode}`, { method: "POST", body: JSON.stringify(body) });
    $("fPass").value = "";
    if (pending && authReturn === "save") {
      const p = pending; pending = null;
      show("practiceCard"); $("saveSlot").innerHTML = '<div class="saved">Saving…</div>';
      $("againBtn").textContent = "Next problem →"; $("againBtn").onclick = () => { goDsa(); $("problem").focus(); };
      await saveAttempt(p);
    } else if (authReturn === "work") { show("practiceCard"); work.loaded = true; scheduleSave(); runHint(); }
<<<<<<< HEAD
    else if (authReturn === "doubt") { show("practiceCard"); askDoubt(); }
    else if (authReturn === "teach") { show("practiceCard"); work.loaded = true; scheduleSave(); askTeacher(); }   // questions.js: ask the doubt they typed
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    else route();
  } catch (err) { $("authErr").textContent = err.message; }
  finally { $("authBtn").disabled = false; }
}

/* ---------- wire up ---------- */
/* Mini question on the logged-out home page */
(function tryIt() {
  const opts = ["9 + 2 = 11", "9 - 2 = 7", "2 × 9 = 18"];
  opts.forEach((t, k) => {
    const b = document.createElement("button"); b.className = "opt"; b.textContent = t;
    b.onclick = () => {
      if ($("tryOpts").dataset.done) return;
      if (k === 1) {
        b.className = "opt ok"; $("tryOpts").dataset.done = "1"; floatXP(b, 10);
        $("tryFb").style.color = "var(--ok)";
        $("tryFb").innerHTML = 'Correct! 2 + <b>7</b> = 9, so we look for 7. That\'s step 4 of Two Sum. <button class="link" id="tryMore">Do the full problem →</button>';
        $("tryMore").onclick = startDemo;
      } else { b.className = "opt no"; b.disabled = true; $("tryFb").style.color = "var(--no)"; $("tryFb").textContent = "Not quite. x + ? = target. Try again."; }
    };
    $("tryOpts").appendChild(b);
  });
})();

$("demoBtn").onclick = startDemo; $("warmBtn").onclick = startDemo;
$("runBtn").onclick = runCode; $("lang").onchange = changeLang;
$("codeArea").addEventListener("input", () => scheduleSave());
<<<<<<< HEAD
$("wtCode").onclick = () => setWorkTab("code"); $("wtDraw").onclick = () => setWorkTab("draw"); $("wtNotes").onclick = () => setWorkTab("notes");
=======
$("wtCode").onclick = () => setWorkTab("code"); $("wtDraw").onclick = () => setWorkTab("draw");
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
$("makeBtn").onclick = makeSteps;
$("hintBtn").onclick = showHint; $("nextBtn").onclick = nextStep;
$("signupTop").onclick = () => openAuth("signup", "home"); $("topLogin").onclick = () => openAuth("login", "home");
$("tabSignup").onclick = () => setAuthMode("signup"); $("tabLogin").onclick = () => setAuthMode("login");
$("authForm").onsubmit = submitAuth;
<<<<<<< HEAD
$("authBack").onclick = () => { if ((pending && authReturn === "save") || ["work", "doubt", "teach"].includes(authReturn)) show("practiceCard"); else route(); };
$("logoutBtn").onclick = $("logoutBtn2").onclick = async () => { try { await api("/api/auth/logout", { method: "POST" }); } catch (e) {} me = null; goHome(); };

document.querySelectorAll("[data-page]").forEach(a => a.onclick = (e) => { e.preventDefault(); ({ dsa: goMem, notebook: goNotebook }[a.dataset.page] || goHome)(); window.scrollTo({ top: 0 }); });
window.addEventListener("hashchange", () => { if (location.hash !== "#" + page) route(); });
// Ask "who am I?" right away, but open the first page only after ALL scripts (memory.js, notebook.js...) have loaded.
const domReady = new Promise(ok => document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ok) : ok());
(async () => { try { me = await api("/api/auth/me"); } catch (e) { me = null; } await domReady; route(); })();
=======
$("authBack").onclick = () => { if ((pending && authReturn === "save") || authReturn === "work") show("practiceCard"); else route(); };
$("logoutBtn").onclick = $("logoutBtn2").onclick = async () => { try { await api("/api/auth/logout", { method: "POST" }); } catch (e) {} me = null; goHome(); };

document.querySelectorAll("[data-page]").forEach(a => a.onclick = (e) => { e.preventDefault(); a.dataset.page === "dsa" ? goDsa() : goHome(); window.scrollTo({ top: 0 }); });
window.addEventListener("hashchange", () => { if (location.hash !== "#" + page) route(); });
(async () => { try { me = await api("/api/auth/me"); } catch (e) { me = null; } route(); })();
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
