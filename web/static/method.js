/* The study method, on every problem:
   🧠 think 25 min before the solution opens · 🐢 brute force first · ⚡ then optimize time and space ·
   💻 code it yourself · 📒 log mistakes · 📅 hard problems come back after 1, 3 and 7 days.
   Uses $, api, me, data, problemKey, floatXP, openAuth, paintTop, levelUp, esc from app.js. */

const THINK_MIN = 25, THINK_MS = THINK_MIN * 60 * 1000;
const NEW_SESSION_MS = 12 * 3600 * 1000;      // opened again after 12 h (a revisit day) = think again
const METHOD = { key: null, start: 0, accepted: false, opened: false, done: {}, opt: null };
const CHIPS = [
  ["think", "🧠 Think 25 min", "Think for 25 minutes before the solution opens. Paper first!"],
  ["brute", "🐢 Brute force", "First find the slow idea that surely works."],
  ["optimize", "⚡ Optimize", "Then make it faster, and check the memory too."],
  ["code", "💻 Code it", "Write the code yourself and 🚀 Submit."],
  ["notebook", "📒 Notebook", "Write down your mistake or the pattern, so you don't repeat it."],
  ["revisit", "📅 Revisit", "Hard? It comes back after 1, 3 and 7 days."],
];

function mEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function itemKey(d) { return d.question_id ? "q:" + d.question_id : "w:" + problemKey(d); }

/* ---------- 🧠 think timer ---------- */
function startMethod(d) {
  Object.assign(METHOD, { key: problemKey(d), accepted: false, opened: false, done: {}, opt: null });
  let start = 0;
  try { start = Number(localStorage.getItem("think:" + METHOD.key)) || 0; } catch (e) { /* private mode: timer still runs this visit */ }
  if (!start || Date.now() - start > NEW_SESSION_MS) {
    start = Date.now();
    try { localStorage.setItem("think:" + METHOD.key, String(start)); } catch (e) {}
  }
  METHOD.start = start;
  if (thinkLeft() === 0) { METHOD.opened = true; METHOD.done.think = true; }
  $("methodTip").textContent = "";
  paintChips(d); tickThink();
}
function thinkLeft() { return Math.max(0, THINK_MS - (Date.now() - METHOD.start)); }
function solutionOpen() { return METHOD.accepted || thinkLeft() === 0; }
function minsLeft() { return Math.max(1, Math.ceil(thinkLeft() / 60000)); }

function tickThink() {
  if (!METHOD.key || $("practiceCard").classList.contains("hidden")) return;
  const left = thinkLeft(), used = THINK_MS - left, mins = used / 60000;
  const m = Math.floor(used / 60000), s = Math.floor(used / 1000) % 60;
  $("thinkClock").textContent = left ? `${m}:${String(s).padStart(2, "0")} / ${THINK_MIN}:00` : `✓ ${THINK_MIN} min`;
  $("thinkBar").style.width = Math.min(100, used / THINK_MS * 100) + "%";
  $("thinkText").textContent = METHOD.accepted ? "✅ Solved it yourself! Solution is open."
    : !left ? "🧠 25 min done. Solution is open, but try once more first!"
    : mins < 10 ? "✏️ Think on paper. Brute force first. No peeking!"
    : mins < 20 ? "Stuck? Try a 💡 hint or 🤔 ask a doubt."
    : "Almost there. Keep going!";
  $("methodBar").classList.toggle("open", solutionOpen());
  if ($("lockLeft")) $("lockLeft").textContent = minsLeft() + " min";
  if (!left && !METHOD.opened) {
    METHOD.opened = true; markMethod("think");
    floatXP($("thinkClock"), 0, "🧠 25 min of real thinking!", "big");
    refreshLocks();
  }
}
setInterval(tickThink, 1000);

/* ---------- the 6 chips: tap one to see what it means ---------- */
function paintChips(d) {
  const box = $("mchips"); box.innerHTML = "";
  CHIPS.forEach(([k, label, tip]) => {
    if (k === "code" && !d.question_id) return;                         // Submit exists for our questions only
    if (k === "brute" && !d.brute && !(d.steps || []).some(s => s.stage === "brute_force")) return;
    if (k === "optimize" && !(d.brute && d.brute.time)) return;
    const b = mEl("button", "", label); b.type = "button"; b.dataset.k = k; b.dataset.label = label;
    b.onclick = () => { $("methodTip").textContent = (METHOD.done[k] ? "✓ Done. " : "") + tip; };
    box.appendChild(b);
    if (METHOD.done[k]) setChip(b);
  });
}
function setChip(b) { b.classList.add("done"); b.textContent = "✓ " + b.dataset.label.replace(/^\S+\s/, ""); }
function markMethod(k) {
  if (METHOD.done[k]) return;
  METHOD.done[k] = true;
  const b = document.querySelector(`#mchips [data-k="${k}"]`); if (b) setChip(b);
}
function methodAccepted() { METHOD.accepted = true; markMethod("code"); tickThink(); refreshLocks(); }

/* Locked things open when the 25 minutes are up or the code is Accepted. */
function refreshLocks() {
  const lock = $("codeLock"), det = $("codeDetails");
  if (lock && det) { lock.classList.toggle("hidden", solutionOpen()); det.classList.toggle("hidden", !solutionOpen()); }
  if (typeof NOTES !== "undefined" && NOTES.built && $("wtNotes").getAttribute("aria-selected") === "true") paintNotes();
}

/* ---------- 🐢 brute force, then ⚡ optimize ---------- */
const TIME_CHOICES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(2^n)"];
const SPACE_CHOICES = ["O(1)", "O(log n)", "O(n)", "O(n^2)"];
const bigO = (t) => String(t).toLowerCase().replace(/\s+/g, "").replace("²", "^2");
function shuffled(a) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }

/* 3 options: the right one, the brute force's value (a classic trap), one more. */
function choicesFor(right, pool, trap) {
  const pick = [];
  if (trap && bigO(trap) !== bigO(right)) pick.push(trap);
  shuffled(pool).forEach(c => { if (pick.length < 2 && bigO(c) !== bigO(right) && !pick.some(p => bigO(p) === bigO(c))) pick.push(c); });
  const options = shuffled([right, ...pick]);
  return { options, answer: options.indexOf(right) };
}

function optimizeTurns(d) {
  const b = d.brute, s = d.solution;
  return [
    { question: `Brute force takes ${b.time} time. How fast is the best solution?`, ...choicesFor(s.time, TIME_CHOICES, b.time),
      hint: "Think of the key insight: how many times do we touch each item now?", explain: `The best solution takes ${s.time} time.` },
    { question: `Brute force uses ${b.space} extra space. How much does the best solution use?`, ...choicesFor(s.space, SPACE_CHOICES, b.space),
      hint: "What extra thing does the fast idea keep? A map? A few variables?", explain: `It uses ${s.space} extra space.` },
  ];
}

function bruteCard(b) {
  const c = mEl("div", "brutecard");
  c.innerHTML = `🐢 <b>Brute force:</b> <code>${esc(b.time)}</code> time · <code>${esc(b.space)}</code> space. It works, but it is slow. Next: find something faster.`;
  return c;
}

function ladderCard(d) {
  const b = d.brute, s = d.solution, wrap = mEl("div");
  const lad = mEl("div", "ladder");
  const step = (cls, name, t, sp) => { const x = mEl("div", "lstep " + cls); x.innerHTML = `<span>${name}</span><code>${esc(t)}</code> time<br><code>${esc(sp)}</code> space`; return x; };
  lad.append(step("slow", "🐢 Brute force", b.time, b.space), mEl("div", "arrow", "→"), step("fast", "⚡ Best", s.time, s.space));
  wrap.appendChild(lad);
  const rank = (t, list) => list.findIndex(c => bigO(c) === bigO(t));
  if (rank(s.space, SPACE_CHOICES) > rank(b.space, SPACE_CHOICES)) {
    wrap.appendChild(mEl("p", "muted small", "We use a little more memory to save a lot of time. That's a fair trade."));
  }
  return wrap;
}

/* ---------- 📅 revisit: how did it feel? ---------- */
function revisitBox(d, wrong, hints) {
  const box = mEl("div", "feel");
  const suggest = wrong >= 3 || hints >= 2;
  box.append(mEl("p", "label", "📅 How did it feel?"),
    mEl("p", "small", suggest ? `You had ${wrong} wrong tr${wrong === 1 ? "y" : "ies"} and ${hints} hint${hints === 1 ? "" : "s"}. Marking it Hard is a good idea.`
                              : "Hard problems come back after 1, 3 and 7 days, so you really remember them."));
  const row = mEl("div", "row");
  const hard = mEl("button", suggest ? "primary" : "", "😓 Hard: bring it back");
  const easy = mEl("button", "", "😀 Easy: I got it");
  hard.onclick = () => planRevisit(d, true, box, hard); easy.onclick = () => planRevisit(d, false, box, easy);
  row.append(hard, easy); box.appendChild(row);
  return box;
}

function datePills(dates, stage, today) {
  const box = mEl("div", "datepills");
  dates.forEach((day, n) => {
    const done = stage > n, due = !done && stage === n && day <= today;
    const p = mEl("span", "datepill" + (done ? " done" : due ? " due" : ""));
    const when = new Date(day + "T00:00:00").toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
    p.append(mEl("small", "", `Day ${[1, 3, 7][n]}`), document.createTextNode(done ? "✓ done" : due ? "today" : when));
    box.appendChild(p);
  });
  return box;
}

async function planRevisit(d, hard, box, btn) {
  if (!me) { openAuth("signup", "home"); return; }
  btn.disabled = true;
  try {
    const r = await api("/api/dsa/revisit", { method: "POST", body: JSON.stringify({
      key: itemKey(d), title: d.title, question_id: d.question_id || null, problem_text: d.problem_text || null, hard }) });
    box.innerHTML = "";
    if (r.planned) {
      box.append(mEl("p", "label", "📅 It comes back on"), datePills(r.dates, 0, ""),
                 mEl("p", "small", "It will be in your Today's mission. Solve it again without looking!"));
    } else box.appendChild(mEl("p", "small okt", "👍 Nice! You've got this one. It won't come back."));
    markMethod("revisit");
  } catch (e) {
    btn.disabled = false;
    const p = box.querySelector(".err") || box.appendChild(mEl("p", "err")); p.textContent = e.message;
  }
}

/* ---------- 📒 log a mistake (goes to the Notebook) ---------- */
function mistakeBox(d, prompt, onSaved) {
  const box = mEl("form", "mistakebox");
  const lab = mEl("label", "label", prompt);
  const row = mEl("div", "doubtrow");
  const inp = mEl("input"); inp.maxLength = 300; inp.autocomplete = "off"; inp.placeholder = "e.g. forgot the empty list case";
  const id = "mk" + Math.random().toString(36).slice(2, 8); inp.id = id; lab.htmlFor = id;
  const btn = mEl("button", "primary", "📒 Save"); btn.type = "submit";
  const msg = mEl("p", "small"); msg.setAttribute("aria-live", "polite");
  row.append(inp, btn); box.append(lab, row, msg);
  box.onsubmit = async (e) => {
    e.preventDefault();
    if (!me) { openAuth("signup", "home"); return; }
    const body = inp.value.trim();
    if (body.length < 3) { msg.className = "small err"; msg.textContent = "Write it in a few words."; inp.focus(); return; }
    btn.disabled = true;
    try {
      const r = await api("/api/dsa/mistakes", { method: "POST", body: JSON.stringify({
        body, key: itemKey(d), title: d.title, question_id: d.question_id || null }) });
      inp.value = ""; msg.className = "small okt"; msg.textContent = "✓ Saved to your 📒 Notebook. Add another?";
      markMethod("notebook");
      if (r.xp_earned) { floatXP(btn, r.xp_earned); me.progress = r.progress; paintTop(); if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 700); }
      if (onSaved) onSaved(r.mistake);
    } catch (err) { msg.className = "small err"; msg.textContent = err.message; }
    finally { btn.disabled = false; }
  };
  return box;
}
