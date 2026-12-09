/* Our question bank on the DSA page: map of topics, open a question, Run examples / Submit hidden tests.
   Uses helpers from app.js: $, api, me, data, start, setWorkTab, editor, getCode, outBlock, floatXP,
<<<<<<< HEAD
   confetti, levelUp, paintTop, openAuth, esc.
   Also the "Ask a doubt" box: answers come ONLY from our own checked question notes (RAG). */
=======
   confetti, levelUp, paintTop, openAuth, esc. */
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

const STATUS_ICON = { accepted: "✅", solved: "✓", tried: "◐", new: "○" };
const STATUS_TEXT = { accepted: "Accepted", solved: "Solved with steps", tried: "Tried", new: "Not started" };

async function loadBank() {
  try { paintBank(await api("/api/dsa/map")); }
  catch (e) { $("topics").innerHTML = ""; $("bankCount").textContent = "Couldn't load questions. " + e.message; }
}

<<<<<<< HEAD
/* No questions in our bank yet: say what Guided mode is and give 2 ways to start right now. */
function guidedHowTo() {
  const box = document.createElement("div"); box.className = "howto";
  const p = document.createElement("p"); p.textContent = "Stuck on a problem? Guided mode breaks it into small steps. You answer, we check at once.";
  const ol = document.createElement("ol");
  ["Understand the problem", "Try brute force first", "Find the key trick", "Build the code, piece by piece"].forEach(t => {
    const li = document.createElement("li"); li.textContent = t; ol.appendChild(li); });
  const row = document.createElement("div"); row.className = "row";
  const demo = document.createElement("button"); demo.className = "primary"; demo.textContent = "▶ Try it on Two Sum · 2 min"; demo.onclick = startDemo;
  const paste = document.createElement("button"); paste.textContent = "✍️ Paste my own problem";
  paste.onclick = () => { const t = $("problem"); t.scrollIntoView({ behavior: "smooth", block: "center" }); t.focus(); };
  row.append(demo, paste);
  const note = document.createElement("p"); note.className = "muted small"; note.textContent = "Our own question list is being written and checked. It will show up here.";
  box.append(p, ol, row, note);
  return box;
}

=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
function paintBank(m) {
  const done = m.topics.reduce((a, t) => a + t.done, 0), total = m.topics.reduce((a, t) => a + t.total, 0);
  $("bankCount").textContent = total ? `${done} of ${total} done` : "";
  // 1) one big "Next up" button: the student acts within 10 seconds
  const nu = $("nextUp"); nu.innerHTML = "";
  if (m.next) {
    const b = document.createElement("button"); b.className = "primary nextup";
    const t = document.createElement("span"); t.textContent = `▶ Next up: ${m.next.title}`;
    const s = document.createElement("span"); s.className = "small"; s.textContent = `${m.next.pattern} · ${m.next.difficulty}`;
    b.append(t, s); b.onclick = () => openQuestion(m.next.id, b); nu.appendChild(b);
  } else if (total) {
    nu.innerHTML = '<div class="done-banner">🏆 You finished every question here! More are coming.</div>';
  } else {
<<<<<<< HEAD
    nu.appendChild(guidedHowTo());
  }
  $("bankCard").classList.toggle("empty", !total);
=======
    nu.innerHTML = '<p class="muted small">Questions are being prepared. Paste any problem below meanwhile.</p>';
  }
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  // 2) topics -> patterns -> families -> questions (tap a topic to open it)
  const box = $("topics"); box.innerHTML = "";
  const nextTopic = m.next && m.topics.find(t => t.patterns.some(p => p.families.some(f => f.questions.some(q => q.id === m.next.id))));
  m.topics.forEach(t => {
    const d = document.createElement("details"); d.className = "topic"; d.open = nextTopic ? nextTopic.id === t.id : false;
    const sum = document.createElement("summary");
    const name = document.createElement("b"); name.textContent = t.name;
    const cnt = document.createElement("span"); cnt.className = "muted small"; cnt.textContent = `${t.done}/${t.total}`;
    const bar = document.createElement("div"); bar.className = "pbar"; const fill = document.createElement("i"); bar.appendChild(fill);
    sum.append(name, cnt, bar); d.appendChild(sum);
    requestAnimationFrame(() => { fill.style.width = (t.total ? t.done / t.total * 100 : 0) + "%"; });
    t.patterns.forEach(p => {
      const pl = document.createElement("p"); pl.className = "label pat"; pl.textContent = `${p.name} · ${p.done}/${p.total}`; d.appendChild(pl);
      p.families.forEach(f => {
        const ul = document.createElement("ul"); ul.className = "qlist"; ul.setAttribute("aria-label", f.name);
        f.questions.forEach(q => {
          const li = document.createElement("li"); const b = document.createElement("button"); b.className = "qrow " + q.status;
          const ic = document.createElement("span"); ic.className = "qic"; ic.textContent = STATUS_ICON[q.status]; ic.title = STATUS_TEXT[q.status];
          const ti = document.createElement("span"); ti.className = "qt"; ti.textContent = q.title;
          const df = document.createElement("span"); df.className = "badge " + q.difficulty.toLowerCase(); df.textContent = q.difficulty;
          b.append(ic, ti, df); b.setAttribute("aria-label", `${q.title}, ${q.difficulty}, ${STATUS_TEXT[q.status]}`);
          b.onclick = () => openQuestion(q.id, b);
          li.appendChild(b); ul.appendChild(li);
        });
        d.appendChild(ul);
      });
    });
    box.appendChild(d);
  });
}

async function openQuestion(id, btn) {
  if (btn) btn.disabled = true;
  try { start(await api(`/api/dsa/question/${id}`), null); }
  catch (e) { $("bankCount").textContent = e.message; }
  finally { if (btn) btn.disabled = false; }
}

/* Extra bits on the practice screen when it is one of OUR questions. */
function paintQuestionExtras(d) {
  const isQ = !!d.question_id;
  $("qTools").classList.toggle("hidden", !isQ);
  $("qMeta").textContent = isQ ? `${d.pattern} · ${d.hidden_tests} hidden tests` : "";
  const links = $("qLinks"); links.innerHTML = "";
  (d.practice_links || []).forEach(l => {
    const a = document.createElement("a"); a.className = "plink"; a.href = l.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    a.textContent = (l.site === "LeetCode" ? "🔗 Practise similar on LeetCode" : `🔗 More practice on Codeforces: ${l.label}`);
    links.appendChild(a);
  });
  $("runTestsBtn").classList.toggle("hidden", !isQ); $("submitBtn").classList.toggle("hidden", !isQ);
  $("runBtn").classList.toggle("primary", !isQ); $("runBtn").textContent = isQ ? "▶ Run my input" : "▶ Run";
<<<<<<< HEAD
  $("teachBtn").classList.toggle("hidden", !isQ); $("teachOut").innerHTML = ""; lastFail = null;
  $("dryOut").classList.add("hidden");   // dryrun.js: a new problem starts with no old dry run
  $("doubtBox").classList.toggle("hidden", !isQ); $("doubtIn").value = ""; $("doubtOut").innerHTML = ""; lastSubmission = null;
}

/* ---------- Teacher feedback on MY code ---------- */
let lastFail = null;   // the failing test the student is looking at (from the last Run/Submit)
const VERDICT = { correct: ["✅ Your code solves it", "ok"], close: ["🟡 Very close: right idea, small slip", "mid"], rethink: ["🔁 The idea needs a rethink", "no"] };

async function askTeacher() {
  const out = $("teachOut"), btn = $("teachBtn"), code = getCode().trim();
  if (code.length < 20) { out.innerHTML = '<p class="err small">Write a few lines of code first. Even a rough try is fine!</p>'; return; }
  if (!me) { openAuth("signup", "teach"); return; }
  out.innerHTML = '<div class="answer loading"><span class="dotty">Your teacher is reading your code</span></div>';
  out.scrollIntoView({ behavior: "smooth", block: "nearest" });
  btn.disabled = true;
  try {
    const r = await api(`/api/dsa/feedback/${data.question_id}`, { method: "POST", body: JSON.stringify({ language: $("lang").value, code, failed: lastFail }) });
    out.innerHTML = "";
    const card = document.createElement("div"); card.className = "teach";
    const [vtext, vcls] = VERDICT[r.verdict];
    const v = document.createElement("div"); v.className = "tverdict " + vcls; v.textContent = vtext; card.appendChild(v);
    [["✅ You got right", r.good], ["🔍 Where you missed", r.missed]].forEach(([label, text]) => {
      const l = document.createElement("p"); l.className = "label"; l.textContent = label;
      const t = document.createElement("p"); t.textContent = text; card.append(l, t);
    });
    // the student thinks first: the "try next" hint opens only when they tap
    const q = document.createElement("p"); q.className = "tq"; q.textContent = "🤔 " + r.ask; card.appendChild(q);
    const more = document.createElement("button"); more.textContent = "I thought about it → show what to try";
    const nx = document.createElement("div"); nx.className = "match ok hidden"; nx.textContent = "👉 Try next: " + r.next;
    more.onclick = () => { nx.classList.remove("hidden"); more.remove(); };
    card.append(more, nx);
    if (!r.tested) { const n = document.createElement("p"); n.className = "muted small"; n.textContent = "Tip: press 🧪 Run examples first. Then the teacher can see exactly which test fails."; card.appendChild(n); }
    out.appendChild(card);
    if (r.xp_earned) {
      floatXP(btn, r.xp_earned); me.progress = r.progress; paintTop();
      if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 900);
    }
  } catch (err) {
    if (err.status === 401) { me = null; paintTop(); openAuth("login", "teach"); return; }
    out.innerHTML = ""; const p = document.createElement("p"); p.className = "err small"; p.textContent = err.message; out.appendChild(p);
  } finally { btn.disabled = false; }
}

/* ---------- 🧑‍🏫 Tutor (dsa_tutor agent): one hint level at a time ----------
   Level 1 points at the problem, level 2 names the idea, level 3 gives the step in words. Never the code. */
let lastSubmission = null;   // id of the last Run/Submit (the tutor reads its failing test)

function ladder(level) {
  const box = document.createElement("div"); box.className = "ladderdots";
  ["Where", "Idea", "Step"].forEach((name, n) => {
    const d = document.createElement("span"); d.className = n < level ? "on" : ""; d.textContent = `${n + 1} ${name}`; box.appendChild(d);
  });
  return box;
}

async function askTutor(mode, message, out, btn) {
  if (!me) { openAuth("signup", mode === "doubt" ? "doubt" : "teach"); return; }
  out.innerHTML = '<div class="answer loading"><span class="dotty">The tutor is thinking</span></div>';
  out.scrollIntoView({ behavior: "smooth", block: "nearest" });
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/dsa/tutor/${data.question_id}`, { method: "POST", body: JSON.stringify({
      mode, message, code: getCode().trim().length >= 20 ? getCode() : "", submission_id: mode === "code_failed" ? lastSubmission : null }) });
    out.innerHTML = "";
    const card = document.createElement("div"); card.className = "answer";
    if (message) { const q = document.createElement("p"); q.className = "muted small"; q.textContent = "You asked: " + message; card.appendChild(q); }
    card.appendChild(ladder(r.hint_level));
    const a = document.createElement("p"); a.className = "atext"; a.textContent = r.reply; card.appendChild(a);
    if (r.related) {
      const rel = document.createElement("button"); rel.className = "link small"; rel.textContent = `🔗 Same trick: ${r.related.title}`;
      rel.onclick = () => openQuestion(r.related.id, rel); card.appendChild(rel);
    }
    if (r.hint_level < 3) {
      const more = document.createElement("button"); more.className = "small"; more.style.marginTop = "8px";
      more.textContent = "Still stuck? Next hint →";
      more.onclick = () => askTutor(mode, mode === "doubt" ? (message || "I am still stuck") : "I am still stuck", out, more);
      card.appendChild(more);
    }
    out.appendChild(card);
    if (r.xp_earned) { floatXP(btn || card, r.xp_earned); me.progress = r.progress; paintTop(); if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 900); }
    if (typeof r.doubts_left === "number" && r.doubts_left <= 5) {
      const left = document.createElement("p"); left.className = "muted small"; left.textContent = `${r.doubts_left} AI questions left today`; out.appendChild(left);
    }
  } catch (err) {
    if (err.status === 401) { me = null; paintTop(); openAuth("login", "doubt"); return; }
    out.innerHTML = ""; const p = document.createElement("p"); p.className = "err small"; p.textContent = err.message; out.appendChild(p);
  } finally { if (btn) btn.disabled = false; }
}

async function askDoubt(e) {
  if (e) e.preventDefault();
  const input = $("doubtIn"), doubt = input.value.trim();
  if (doubt.length < 3) { $("doubtOut").innerHTML = '<p class="err small">Type your doubt in a few words first.</p>'; input.focus(); return; }
  await askTutor("doubt", doubt, $("doubtOut"), $("doubtBtn"));
  input.value = "";
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
}

function toCompiler() {
  setWorkTab("code");
  $("workCard").scrollIntoView({ behavior: "smooth", block: "start" });
  if (editor) setTimeout(() => editor.focus(), 400);
}

async function runTests(kind) {
  const out = $("runOut");
  if (!me) { runCode(); return; }                     // shows "sign up to run your code"
  if ($("lang").value !== "python") {
    out.innerHTML = ""; const p = document.createElement("p"); p.className = "err";
    p.textContent = "Tests run in Python for now. Switch to Python, or use ▶ Run my input."; out.appendChild(p); return;
  }
  const btn = kind === "submit" ? $("submitBtn") : $("runTestsBtn"), label = btn.textContent;
  btn.disabled = true; btn.textContent = kind === "submit" ? "Checking hidden tests…" : "Running…"; out.innerHTML = "";
  try {
    const r = await api(`/api/dsa/${kind}/${data.question_id}`, { method: "POST", body: JSON.stringify({ language: "python", code: getCode() }) });
    const ok = r.status === "Accepted";
<<<<<<< HEAD
    lastSubmission = r.submission_id || null;
    if (ok && kind === "submit") { data.done_now = true; methodAccepted(); }   // unlocks key points + full solution
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    const st = document.createElement("div"); st.className = "runstat " + (ok ? "ok" : "no");
    st.textContent = kind === "submit"
      ? (ok ? `✅ Accepted! All ${r.total} hidden tests passed` : `✗ ${r.status}: ${r.passed} of ${r.total} hidden tests passed`)
      : (ok ? `✓ Both examples pass. Now try 🚀 Submit` : `✗ ${r.passed} of ${r.total} examples pass`);
    out.appendChild(st);
    const chips = document.createElement("div"); chips.className = "tchips";
    r.rows.forEach(row => { const c = document.createElement("span"); c.className = row.pass ? "ok" : "no"; c.textContent = row.pass ? "✓" : "✗"; c.title = `Test ${row.n}`; chips.appendChild(c); });
    out.appendChild(chips);
    r.rows.filter(row => "input" in row && !(kind === "run" && row.pass && ok)).forEach(row => {
      out.appendChild(outBlock(`Test ${row.n} input`, row.input));
      out.appendChild(outBlock("Expected", row.expected));
      out.appendChild(outBlock(row.error ? "Your output (then it crashed)" : "Your output", (row.got || "(nothing printed)") + (row.error ? "\n" + row.error : "")));
    });
    if (r.status === "Error" && r.stderr) out.appendChild(outBlock("Error", r.stderr));
<<<<<<< HEAD
    const bad = r.rows.find(row => !row.pass && "input" in row);
    lastFail = bad ? { input: String(bad.input).slice(0, 600), expected: String(bad.expected).slice(0, 300), got: String(bad.got || "").slice(0, 300) } : null;
    if (!ok) {   // stuck? one tap brings the teacher
      const t = document.createElement("button"); t.className = "teachcta"; t.textContent = "🧑‍🏫 Get a hint from the tutor";
      const hintOut = document.createElement("div");
      t.onclick = () => askTutor("code_failed", "My code fails this test. Where should I look?", hintOut, t);
      out.append(t, hintOut);
      if (me) out.appendChild(mistakeBox(data, "❌ Found the bug? Log the mistake so you don't repeat it."));
    }
    if (r.hint) { const h = document.createElement("div"); h.className = "match no"; h.textContent = "💡 Hint: " + r.hint; out.appendChild(h); }
    if (r.revisit) {
      const v = document.createElement("div"); v.className = "match ok";
      v.textContent = r.revisit.mastered ? "🏆 All 3 revisits done. Mastered!" : `📅 Revisit ${r.revisit.stage} of 3 done ✓`;
      out.appendChild(v);
    }
=======
    if (r.hint) { const h = document.createElement("div"); h.className = "match no"; h.textContent = "💡 Hint: " + r.hint; out.appendChild(h); }
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    if (r.xp_earned) {
      floatXP(btn, r.xp_earned); confetti(60);
      me.progress = r.progress; paintTop();
      const w = document.createElement("div"); w.className = "match ok";
      w.textContent = `🎉 +${r.xp_earned} XP for solving it in code!` + (data.next ? ` Next up: ${data.next.title}.` : "");
      out.appendChild(w);
      if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 900);
    } else if (ok && kind === "submit") {
      const w = document.createElement("div"); w.className = "match ok"; w.textContent = "Accepted again. Your XP for this one was already given."; out.appendChild(w);
    }
    $("runsLeft").textContent = `${r.runs_left} runs left today`;
  } catch (e) {
    if (e.status === 401) { me = null; paintTop(); openAuth("login", "work"); }
    else { const p = document.createElement("p"); p.className = "err"; p.textContent = e.message; out.appendChild(p); }
  } finally { btn.disabled = false; btn.textContent = label; }
}

document.addEventListener("DOMContentLoaded", () => {
  $("toCompiler").onclick = toCompiler;
  $("runTestsBtn").onclick = () => runTests("run");
  $("submitBtn").onclick = () => runTests("submit");
<<<<<<< HEAD
  $("doubtForm").onsubmit = askDoubt;
  $("teachBtn").onclick = askTeacher;
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
});
