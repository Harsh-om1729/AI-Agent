/* 📒 Notebook page: my mistakes, my pattern notes, and the hard problems coming back (day 1, 3, 7).
   Uses $, api, me, show, setNav, paintTop, openAuth, floatXP, levelUp from app.js; noteEditor, NOTES from notes.js;
   datePills from method.js; openQuestion from questions.js; startTask from home.js. */

const NB = { open: new Set() };

async function goNotebook() {
  paintTop(); setNav("notebook"); show("notebookPage");
  $("nbGuest").classList.toggle("hidden", !!me);
  ["mistakeForm", "nbMistakes", "nbRevisits", "nbPatterns"].forEach(id => $(id).classList.toggle("hidden", !me));
  $("mistakeMsg").textContent = "";
  if (!me) return;
  try { paintNotebook(await api("/api/dsa/notebook")); }
  catch (e) {
    if (e.status === 401) { me = null; goNotebook(); return; }
    $("mistakeMsg").className = "small err"; $("mistakeMsg").textContent = "Couldn't load your notebook. " + e.message;
  }
}

function nEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
const shortDay = (iso) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

function paintNotebook(nb) {
  paintMistakes(nb.mistakes);
  paintRevisits(nb.revisits, nb.today);
  paintPatterns(nb);
}

/* ---------- ❌ mistakes ---------- */
function paintMistakes(list) {
  const ul = $("mistakeList"); ul.innerHTML = "";
  $("nbMCount").textContent = list.length ? `${list.length} logged` : "";
  if (!list.length) ul.appendChild(nEl("li", "muted small", "No mistakes yet. Log one above after a wrong try. Each one saves you marks later!"));
  list.forEach(m => ul.appendChild(mistakeRow(m)));
}

function mistakeRow(m) {
  const li = nEl("li"), main = nEl("div", "nbmain");
  main.appendChild(nEl("b", "", m.body));
  const meta = nEl("div", "muted small");
  if (m.title && m.question_id) {
    const open = nEl("button", "link small", m.title); open.onclick = () => openQuestion(m.question_id, open);
    meta.append(open, document.createTextNode(" · "));
  } else if (m.title) meta.append(document.createTextNode(m.title + " · "));
  meta.append(document.createTextNode(shortDay(m.created_at)));
  main.appendChild(meta);
  const del = nEl("button", "link small sdel", "✕"); del.setAttribute("aria-label", "Delete this mistake");
  del.onclick = async () => {
    if (del.dataset.armed !== "1") { del.dataset.armed = "1"; del.textContent = "Delete?"; setTimeout(() => { del.dataset.armed = ""; del.textContent = "✕"; }, 3000); return; }
    try { await api("/api/dsa/mistakes/" + m.id, { method: "DELETE" }); li.remove(); $("nbMCount").textContent = `${$("mistakeList").children.length} logged`; }
    catch (e) { del.textContent = "✕"; $("mistakeMsg").className = "small err"; $("mistakeMsg").textContent = e.message; }
  };
  li.append(main, del);
  return li;
}

async function logGeneralMistake(e) {
  e.preventDefault();
  const inp = $("mistakeIn"), msg = $("mistakeMsg"), btn = $("mistakeForm").querySelector("button"), body = inp.value.trim();
  if (body.length < 3) { msg.className = "small err"; msg.textContent = "Write the mistake in a few words."; inp.focus(); return; }
  btn.disabled = true;
  try {
    const r = await api("/api/dsa/mistakes", { method: "POST", body: JSON.stringify({ body }) });
    inp.value = ""; msg.className = "small okt"; msg.textContent = "✓ Logged. Read your notebook before the next test!";
    const ul = $("mistakeList"); if (ul.querySelector(".muted")) ul.innerHTML = "";
    ul.prepend(mistakeRow(r.mistake)); $("nbMCount").textContent = `${ul.children.length} logged`;
    if (r.xp_earned) { floatXP(btn, r.xp_earned); me.progress = r.progress; paintTop(); if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 700); }
  } catch (err) { msg.className = "small err"; msg.textContent = err.message; }
  finally { btn.disabled = false; }
}

/* ---------- 📅 coming back ---------- */
function paintRevisits(list, today) {
  const ul = $("revisitList"); ul.innerHTML = "";
  if (!list.length) { ul.appendChild(nEl("li", "muted small", "Nothing planned. When a problem feels hard, tap 😓 Hard at the end. It comes back after 1, 3 and 7 days.")); return; }
  list.forEach(v => {
    const li = nEl("li"), main = nEl("div", "nbmain");
    main.append(nEl("b", "", v.mastered ? "🏆 " + v.title : v.title), datePills(v.dates, v.stage, today));
    li.appendChild(main);
    if (!v.mastered && v.due_on <= today) {
      const go = nEl("button", "primary", "▶ Revisit now");
      go.onclick = () => startTask({ kind: "revisit", title: v.title, question_id: v.question_id, problem_text: v.problem_text }, go);
      li.appendChild(go);
    }
    ul.appendChild(li);
  });
}

/* ---------- 🧩 patterns: one note per pattern ---------- */
function paintPatterns(nb) {
  const total = nb.patterns.reduce((a, t) => a + t.patterns.length, 0);
  $("nbPCount").textContent = `${nb.pattern_notes} of ${total} written`;
  requestAnimationFrame(() => { $("nbPBar").style.width = (total ? nb.pattern_notes / total * 100 : 0) + "%"; });
  const box = $("patternList"); box.innerHTML = "";
  nb.patterns.forEach(t => {
    box.appendChild(nEl("p", "label pat", t.topic));
    t.patterns.forEach(p => {
      const key = "p:" + p.id, det = nEl("details", "topic nbpat");
      det.open = NB.open.has(key);
      const sum = nEl("summary");
      sum.append(nEl("b", "", p.name), nEl("span", "small " + (p.note ? "okt" : "muted"), p.note ? "✓ written" : "✏️ write"));
      det.appendChild(sum);
      det.ontoggle = () => {
        if (!det.open) { NB.open.delete(key); return; }
        NB.open.add(key);
        if (!det.querySelector(".notebox")) {
          NOTES.vals[key] = p.note;
          det.appendChild(noteEditor(key, "What every problem of this pattern has in common", "e.g. need counts? use a map\n- when: ...\n- trick: ..."));
        }
        const ta = det.querySelector("textarea"); if (ta) ta.focus();
      };
      box.appendChild(det);
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  $("mistakeForm").onsubmit = logGeneralMistake;
  $("nbSignup").onclick = () => openAuth("signup", "home");
  $("nbLogin").onclick = () => openAuth("login", "home");
});
