/* Notes tab (key points + my notes), the recall prompt on a question, and the recall quiz card.
   Uses helpers from app.js: $, api, me, data, problemKey, openAuth, paintTop, floatXP, confetti, levelUp. */

const NOTES = { key: null, vals: {}, loaded: false, built: false, peek: false };
let quizAutoStart = false;    // set by the Home mission "Recall quiz" task

/* ---------- tiny safe markdown: **bold**, `code`, - bullets, # heading ---------- */
function mdLite(text) {
  const inline = s => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  let html = "", list = false;
  String(text).split("\n").forEach(line => {
    const t = line.trim(), bullet = /^[-*]\s+/.test(t);
    if (bullet && !list) { html += "<ul>"; list = true; }
    if (!bullet && list) { html += "</ul>"; list = false; }
    if (bullet) html += "<li>" + inline(t.replace(/^[-*]\s+/, "")) + "</li>";
    else if (/^#+\s/.test(t)) html += "<p><b>" + inline(t.replace(/^#+\s+/, "")) + "</b></p>";
    else if (t) html += "<p>" + inline(t) + "</p>";
  });
  return html + (list ? "</ul>" : "");
}

function noteKeys(d) {
  const q = d.question_id ? "q:" + d.question_id : "w:" + problemKey(d);
  return { q, p: d.pattern_id ? "p:" + d.pattern_id : null };
}

/* Called by start() for every problem: fresh Notes tab + "remember your trick?" prompt. */
async function resetNotes(d) {
  const keys = noteKeys(d);
  Object.assign(NOTES, { key: keys.q, vals: {}, loaded: false, built: false, peek: false });
  $("notesPane").innerHTML = "";
  $("recallBox").classList.add("hidden"); $("recallNote").classList.add("hidden"); $("recallShow").classList.remove("hidden");
  if (me) {
    await loadNotes(d);
    const mine = NOTES.vals[keys.q];
    if (mine && NOTES.key === keys.q) {
      $("recallNote").innerHTML = mdLite(mine);
      $("recallBox").classList.remove("hidden");
    }
  }
  if (NOTES.key === keys.q && $("wtNotes").getAttribute("aria-selected") === "true") paintNotes();   // tab already open
}

async function loadNotes(d) {
  if (NOTES.loaded || !me) return;
  const k = noteKeys(d), want = [k.q, k.p].filter(Boolean).join(",");
  try { NOTES.vals = (await api("/api/dsa/notes?keys=" + encodeURIComponent(want))).notes; NOTES.loaded = true; }
  catch (e) { NOTES.vals = {}; }
}

/* ---------- 📝 Notes tab ---------- */
async function paintNotes() {
  const pane = $("notesPane"), d = data;
  if (!d) return;
  if (!NOTES.built) {
    if (NOTES.building) return;
    NOTES.building = true;
    try { await buildNotes(pane, d); } finally { NOTES.building = false; }
  } else {
    const old = pane.querySelector(".kp"); if (old) old.replaceWith(keyPointsCard(d));   // may have unlocked since
  }
}

async function buildNotes(pane, d) {
  {
    pane.innerHTML = "";
    pane.appendChild(keyPointsCard(d));
    if (!me) {
      const box = document.createElement("div"); box.className = "savebox";
      const p = document.createElement("p"); p.style.margin = "0 0 10px"; p.textContent = "📝 Sign up to keep your own notes. They come back when you revise.";
      const b = document.createElement("button"); b.className = "primary"; b.textContent = "Sign up to save notes";
      b.onclick = () => openAuth("signup", "work");
      box.append(p, b); pane.appendChild(box);
      NOTES.built = true; return;
    }
    await loadNotes(d);
    const k = noteKeys(d);
    pane.appendChild(noteEditor(k.q, "📝 My note for this problem", "The trick in your own words, e.g.\n- count letters with a map\n- `if count < 0: return false`"));
    if (k.p) pane.appendChild(noteEditor(k.p, `🧩 Pattern note: ${d.pattern}`, "What every problem of this pattern has in common, e.g. 'need counts? use a map'"));
    const tip = document.createElement("p"); tip.className = "muted small";
    tip.textContent = "Tip: **bold**, `code`, - bullets. Your notes come back in the 🧠 recall quiz.";
    pane.appendChild(tip);
    pane.appendChild(await mistakesHere(d));
    NOTES.built = true;
  }
}

/* ❌ My mistakes on this problem (the same list is in the 📒 Notebook) */
async function mistakesHere(d) {
  const box = document.createElement("div"); box.className = "notebox";
  const lab = document.createElement("p"); lab.className = "label"; lab.textContent = "❌ My mistakes on this problem";
  const ul = document.createElement("ul"); ul.className = "nblist small";
  const add = (m) => { const li = document.createElement("li"); li.textContent = m.body; ul.prepend(li); };
  try { (await api("/api/dsa/mistakes?key=" + encodeURIComponent(itemKey(d)))).mistakes.reverse().forEach(add); } catch (e) { /* the box still works */ }
  box.append(lab, ul, mistakeBox(d, "Log a new one", add));
  return box;
}

function keyPointsCard(d) {
  const s = d.solution || {}, card = document.createElement("div"); card.className = "kp";
  const head = document.createElement("div"); head.className = "row between";
  const h = document.createElement("b"); h.textContent = "🔑 Key points"; head.appendChild(h);
  card.appendChild(head);
  const unlocked = d.done_now || solutionOpen();      // method.js: 25 min of thinking, or Accepted
  if (!unlocked) {
    const p = document.createElement("p"); p.className = "muted small"; p.style.margin = "6px 0 0";
    p.textContent = `🔒 Opens when you finish the steps, pass Submit, or after 25 min of thinking (${minsLeft()} min left). Try to find them yourself!`;
    card.appendChild(p); return card;
  }
  const chips = document.createElement("div"); chips.className = "kpchips";
  [["Pattern", d.pattern], ["Time", s.time], ["Space", s.space]].forEach(([k, v]) => {
    if (!v) return;
    const c = document.createElement("span"); c.className = "kpchip";
    const a = document.createElement("span"); a.className = "muted"; a.textContent = k + " ";
    const b = document.createElement("b"); b.textContent = v; c.append(a, b); chips.appendChild(c);
  });
  card.appendChild(chips);
  const pts = d.key_points || [];
  if (pts.length) {
    const ul = document.createElement("ul"); ul.className = "kplist";
    pts.forEach(t => { const li = document.createElement("li"); li.textContent = t; ul.appendChild(li); });
    card.appendChild(ul);
  }
  if (me && (pts.length || s.time)) {
    const add = document.createElement("button"); add.className = "link small"; add.textContent = "➕ Add these to my note";
    add.onclick = () => {
      const ta = document.querySelector(`.notebox[data-key="${NOTES.key}"] textarea`); if (!ta) return;
      const lines = [d.pattern && `- Pattern: ${d.pattern}`, s.time && `- Time ${s.time}, space ${s.space || "?"}`, ...pts.map(t => "- " + t)].filter(Boolean);
      ta.value = (ta.value.trim() ? ta.value.trim() + "\n" : "") + lines.join("\n");
      ta.dispatchEvent(new Event("input")); add.textContent = "✓ Added"; add.disabled = true;
    };
    card.appendChild(add);
  }
  return card;
}

/* Parts of a good pattern note. Tap a chip = a new line starts with it; the meter fills per part written. */
const NOTE_PARTS = [
  { chip: "+ When to use", line: "- when: ", re: /^\s*[-*]?\s*when\s*:\s*\S/im },
  { chip: "+ Trick", line: "- trick: ", re: /^\s*[-*]?\s*trick\s*:\s*\S/im },
  { chip: "+ Example", line: "- example: ", re: /^\s*[-*]?\s*example\s*:\s*\S/im },
  { chip: "+ Trap", line: "- trap: ", re: /^\s*[-*]?\s*trap\s*:\s*\S/im },
];

/* The textarea grows with the text, so you never write inside a tiny scroll box. */
function autoGrow(ta) {
  const fit = () => { if (ta.closest(".writesheet")) { ta.style.height = ""; return; } ta.style.height = "auto"; ta.style.height = (ta.scrollHeight + 4) + "px"; };
  ta.addEventListener("input", fit);
  requestAnimationFrame(fit);
  return fit;
}

/* Put text at the cursor on a new line (used by the chips). */
function insertLine(ta, text) {
  const s = ta.selectionStart ?? ta.value.length, before = ta.value.slice(0, s), after = ta.value.slice(s);
  const pre = before && !before.endsWith("\n") ? "\n" : "";
  ta.value = before + pre + text + after;
  const at = (before + pre + text).length;
  ta.focus(); ta.setSelectionRange(at, at);
  ta.dispatchEvent(new Event("input"));
}

/* ⤢ Big page: the same textarea moves into a full-screen sheet of notebook paper, and back on close. */
function openWriteSheet(box, title) {
  const home = box.querySelector(".notework"), back = document.createComment("note");
  home.replaceWith(back);
  const sheet = document.createElement("div"); sheet.className = "writesheet"; sheet.setAttribute("role", "dialog"); sheet.setAttribute("aria-label", title);
  const bar = document.createElement("div"); bar.className = "row between wsbar";
  const h = document.createElement("b"); h.textContent = title;
  const done = document.createElement("button"); done.className = "primary"; done.textContent = "✓ Done";
  bar.append(h, done); sheet.append(bar, home);
  document.body.appendChild(sheet); document.body.classList.add("noscroll");
  const ta = home.querySelector("textarea"); ta.style.height = ""; ta.focus();
  const close = () => {
    document.removeEventListener("keydown", onKey);
    ta.dispatchEvent(new Event("blur"));
    back.replaceWith(home); sheet.remove(); document.body.classList.remove("noscroll");
    ta.dispatchEvent(new Event("input")); ta.focus();
  };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", onKey);
  done.onclick = close;
}

function noteEditor(key, label, placeholder, opts = {}) {
  const box = document.createElement("div"); box.className = "notebox" + (opts.big ? " big" : ""); box.dataset.key = key;
  const head = document.createElement("div"); head.className = "row between";
  const lab = document.createElement("label"); lab.className = "label"; lab.textContent = label;
  const right = document.createElement("span"); right.className = "row"; right.style.gap = "8px";
  const state = document.createElement("span"); state.className = "muted small";
  const prev = document.createElement("button"); prev.className = "link small"; prev.textContent = "Preview";
  right.append(state, prev); head.append(lab, right);
  const ta = document.createElement("textarea"); ta.rows = opts.big ? 10 : 5; ta.maxLength = 5000; ta.placeholder = placeholder;
  ta.value = NOTES.vals[key] || ""; const id = "note-" + key.replace(/[^a-z0-9]/gi, "-"); ta.id = id; lab.htmlFor = id;
  const md = document.createElement("div"); md.className = "md hidden";
  const work = document.createElement("div"); work.className = "notework";   // the part that moves into the Big page
  box.append(head, work);
  if (opts.big) {
    const chips = document.createElement("div"); chips.className = "notechips";
    NOTE_PARTS.forEach(p => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = p.chip;
      b.onclick = () => insertLine(ta, p.line); chips.appendChild(b);
    });
    const meter = document.createElement("div"); meter.className = "notemeter"; meter.setAttribute("aria-live", "polite");
    const paint = () => {
      const have = NOTE_PARTS.map(p => p.re.test(ta.value));
      [...chips.children].forEach((b, i) => b.classList.toggle("done", have[i]));
      const n = have.filter(Boolean).length;
      meter.innerHTML = `<span class="dots">${NOTE_PARTS.map((_, i) => `<i class="${have[i] ? "on" : ""}"></i>`).join("")}</span>`
        + `<span class="small">${["Tap a chip to start your note", "Good start! Add one more part", "Getting strong 💪", "Almost a perfect note!", "⭐ Perfect note: you can revise from this"][n]}</span>`;
      box.classList.toggle("perfect", n === NOTE_PARTS.length);
    };
    ta.addEventListener("input", paint); paint();
    const big = document.createElement("button"); big.className = "link small"; big.type = "button"; big.textContent = "⤢ Big page";
    big.onclick = () => openWriteSheet(box, label);
    right.prepend(big);
    work.append(chips, ta, md, meter);
  } else work.append(ta, md);
  autoGrow(ta);

  let timer = null, saved = ta.value;
  const save = async () => {
    clearTimeout(timer);
    if (ta.value === saved) return;
    const body = ta.value; state.textContent = "Saving…";
    try {
      await api("/api/dsa/notes", { method: "POST", body: JSON.stringify({ key, body }) });
      saved = body; NOTES.vals[key] = body.trim(); state.textContent = body.trim() ? "Saved ✓" : "";
      box.dispatchEvent(new CustomEvent("notesaved", { bubbles: true, detail: { key, has: !!body.trim() } }));
      if (body.trim()) markMethod("notebook");
    } catch (e) {
      state.textContent = e.status === 401 ? "Log in to save" : "Not saved: " + e.message;
    }
  };
  ta.oninput = () => { state.textContent = "…"; clearTimeout(timer); timer = setTimeout(save, 900); };
  ta.onblur = save;
  prev.onclick = () => {
    const showing = !md.classList.contains("hidden");
    if (!showing) md.innerHTML = mdLite(ta.value) || '<p class="muted">Nothing written yet.</p>';
    md.classList.toggle("hidden", showing); ta.classList.toggle("hidden", !showing);
    prev.textContent = showing ? "Preview" : "Edit";
  };
  return box;
}

/* ---------- 🧠 recall quiz card (DSA page) ---------- */
const QUIZ = { qs: [], i: 0, right: 0, xp: 0, nextOn: [] };

async function loadQuizCard() {
  const body = $("quizBody");
  try {
    const q = await api("/api/dsa/quiz");
    QUIZ.qs = q.questions;
    $("quizDue").textContent = q.due ? `${q.due} due today` : (q.pool ? "All caught up ✓" : "");
    body.innerHTML = "";
    if (!q.pool) {
      const p = document.createElement("p"); p.className = "muted small";
      p.textContent = "Tick a problem Done on the Sheet tracker (or solve one here). It comes back here as a 30-second quiz, right when you're about to forget it.";
      const b = document.createElement("button"); b.textContent = "✅ Open sheet tracker"; b.onclick = () => { location.hash = "#sheet"; };
      body.append(p, b); return;
    }
    const p = document.createElement("p"); p.className = "muted small"; p.style.margin = "4px 0 10px";
    p.textContent = q.due ? "Which pattern? Which complexity? Which problem was your note for? Quick taps, +2 XP each."
                          : "Nothing due. Practise anyway? Your schedule won't move if you get them right.";
    const b = document.createElement("button"); b.className = q.due ? "primary" : "";
    b.textContent = `▶ Start (${q.questions.length} question${q.questions.length > 1 ? "s" : ""})`;
    b.onclick = () => startQuiz();
    body.append(p, b);
    if (quizAutoStart && q.questions.length) { quizAutoStart = false; $("quizCard").scrollIntoView({ behavior: "smooth", block: "center" }); startQuiz(); }
  } catch (e) {
    body.innerHTML = ""; const p = document.createElement("p"); p.className = "err"; p.textContent = e.message; body.appendChild(p);
  }
}

function startQuiz() {
  Object.assign(QUIZ, { i: 0, right: 0, xp: 0, nextOn: [] });
  if (QUIZ.qs.length) showQuizQ(); else loadQuizCard();
}

function showQuizQ() {
  const q = QUIZ.qs[QUIZ.i], body = $("quizBody"); body.innerHTML = "";
  const dots = document.createElement("div"); dots.className = "dots";
  QUIZ.qs.forEach((_, n) => { const d = document.createElement("div"); d.className = "dot" + (n < QUIZ.i ? " done" : n === QUIZ.i ? " on" : ""); dots.appendChild(d); });
  const kind = document.createElement("p"); kind.className = "label";
  kind.textContent = { pattern: "🧩 Which pattern?", time: "⏱ Which complexity?", note: "📝 From your notes" }[q.kind];
  const prompt = document.createElement("p"); prompt.className = "qprompt"; prompt.textContent = q.prompt;
  body.append(dots, kind, prompt);
  const opts = q.options.map(o => {
    const b = document.createElement("button"); b.className = "opt"; b.textContent = o;
    b.onclick = () => answerQuiz(q, o, b, opts); body.appendChild(b); return b;
  });
  opts[0].focus({ preventScroll: true });
}

async function answerQuiz(q, choice, btn, opts) {
  opts.forEach(b => { b.disabled = true; });
  try {
    const r = await api("/api/dsa/quiz/answer", { method: "POST", body: JSON.stringify({ qid: q.qid, choice }) });
    opts.forEach(b => { if (b.textContent === r.answer) b.classList.add("ok"); });
    if (!r.correct) btn.classList.add("no");
    if (r.correct) { QUIZ.right++; QUIZ.xp += r.xp_earned; if (r.xp_earned) floatXP(btn, r.xp_earned); }
    QUIZ.nextOn.push(r.next_on);
    me.progress = r.progress; paintTop();
    if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 700);
    const ex = document.createElement("div"); ex.className = "match " + (r.correct ? "ok" : "no");
    ex.textContent = (r.correct ? "✓ Right! " : "Not quite. ") + r.explain + (r.correct ? "" : " It comes back tomorrow.");
    const next = document.createElement("button"); next.className = "primary"; next.style.marginTop = "10px";
    const last = QUIZ.i === QUIZ.qs.length - 1;
    next.textContent = last ? "See my score" : "Next →";
    next.onclick = () => { QUIZ.i++; last ? quizDone() : showQuizQ(); };
    $("quizBody").append(ex, next); next.focus({ preventScroll: true });
  } catch (e) {
    opts.forEach(b => { b.disabled = false; });
    const p = document.createElement("p"); p.className = "err"; p.textContent = e.message; $("quizBody").appendChild(p);
  }
}

function quizDone() {
  const n = QUIZ.qs.length, body = $("quizBody"); body.innerHTML = "";
  const win = document.createElement("div"); win.className = "win";
  win.innerHTML = `<div class="label">Recall done</div><div class="num">${QUIZ.right}/${n}</div><div class="muted">right · +${QUIZ.xp} XP</div>`;
  const soon = QUIZ.nextOn.filter(Boolean).sort()[0];
  const t = document.createElement("div"); t.className = "teaser";
  t.textContent = QUIZ.right === n ? `🧠 Perfect memory! Next recall ${soon ? "on " + new Date(soon + "T00:00").toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" }) : "soon"}.`
                                   : "Missed ones come back tomorrow. Write a one-line note on them so the trick sticks.";
  const again = document.createElement("button"); again.textContent = "Back"; again.style.marginTop = "10px"; again.onclick = loadQuizCard;
  body.append(win, t, again);
  if (QUIZ.right === n) confetti(50);
  $("quizDue").textContent = "";
}

document.addEventListener("DOMContentLoaded", () => {
  $("recallShow").onclick = () => { $("recallNote").classList.remove("hidden"); $("recallShow").classList.add("hidden"); };
});
