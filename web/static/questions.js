/* Our question bank on the DSA page: map of topics, open a question, Run examples / Submit hidden tests.
   Uses helpers from app.js: $, api, me, data, start, setWorkTab, editor, getCode, outBlock, floatXP,
   confetti, levelUp, paintTop, openAuth, esc. */

const STATUS_ICON = { accepted: "✅", solved: "✓", tried: "◐", new: "○" };
const STATUS_TEXT = { accepted: "Accepted", solved: "Solved with steps", tried: "Tried", new: "Not started" };

async function loadBank() {
  try { paintBank(await api("/api/dsa/map")); }
  catch (e) { $("topics").innerHTML = ""; $("bankCount").textContent = "Couldn't load questions. " + e.message; }
}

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
    nu.innerHTML = '<p class="muted small">Questions are being prepared. Paste any problem below meanwhile.</p>';
  }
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
    if (ok && kind === "submit") data.done_now = true;   // unlocks key points in Notes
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
    if (r.hint) { const h = document.createElement("div"); h.className = "match no"; h.textContent = "💡 Hint: " + r.hint; out.appendChild(h); }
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
});
