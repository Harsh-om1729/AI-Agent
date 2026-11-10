/* 📒 Notebook page: my mistakes, my pattern notes, and the hard problems coming back (day 1, 3, 7).
   Uses $, api, me, show, setNav, paintTop, openAuth, floatXP, levelUp from app.js; noteEditor, NOTES from notes.js;
   datePills from method.js; openQuestion from questions.js; startTask from home.js. */

const NB = { open: new Set() };

async function goNotebook() {
  paintTop(); setNav("notebook"); show("notebookPage");
  $("nbGuest").classList.toggle("hidden", !!me);
  ["mistakeForm", "nbMistakes", "nbMissed", "nbRevisits", "nbPatterns"].forEach(id => $(id).classList.toggle("hidden", !me));
  $("mistakeMsg").textContent = "";
  $("flipBox").classList.add("hidden"); $("flipBox").innerHTML = ""; $("mistakeList").classList.remove("hidden");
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
  paintMissed(nb.missed || []);
  paintRevisits(nb.revisits, nb.today);
  paintPatterns(nb);
}

/* ---------- ❌ mistakes ---------- */
/* A tag is saved as the start of the text, e.g. "[Edge case] forgot []". No new table needed. */
const MISTAKE_TAGS = ["Edge case", "Off-by-one", "Wrong pattern", "Too slow", "Misread", "Syntax"];
const TAG_RE = /^\[([^\]]{1,20})\]\s*/;
const splitTag = (body) => { const m = TAG_RE.exec(body); return m ? { tag: m[1], text: body.slice(m[0].length) } : { tag: "", text: body }; };
NB.list = []; NB.filter = ""; NB.tag = "";

function paintTagPicker() {
  const row = $("mistakeTags"); row.innerHTML = "";
  MISTAKE_TAGS.forEach(t => {
    const b = nEl("button", "tagchip", t); b.type = "button"; b.setAttribute("aria-pressed", String(NB.tag === t));
    b.onclick = () => { NB.tag = NB.tag === t ? "" : t; paintTagPicker(); $("mistakeIn").focus(); };
    row.appendChild(b);
  });
}

function paintMistakes(list) {
  NB.list = list;
  $("nbMCount").textContent = list.length ? `${list.length} logged` : "";
  $("reviewBtn").classList.toggle("hidden", list.length < 2);
  // which kind of mistake do I make most?
  const counts = {};
  list.forEach(m => { const t = splitTag(m.body).tag; if (t) counts[t] = (counts[t] || 0) + 1; });
  const kinds = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const top = $("nbTopMistake");
  top.classList.toggle("hidden", !kinds.length || kinds[0][1] < 2);
  if (kinds.length) top.innerHTML = `🎯 Your top mistake: <mark>${esc(kinds[0][0])}</mark> (${kinds[0][1]} times). Check for it before every Submit.`;
  if (NB.filter && !counts[NB.filter]) NB.filter = "";
  const f = $("mistakeFilter"); f.innerHTML = ""; f.classList.toggle("hidden", kinds.length < 1);
  [["", `All ${list.length}`], ...kinds.map(([t, n]) => [t, `${t} ${n}`])].forEach(([t, text]) => {
    const b = nEl("button", "tagchip", text); b.type = "button"; b.setAttribute("aria-pressed", String(NB.filter === t));
    b.onclick = () => { NB.filter = t; paintMistakes(NB.list); };
    f.appendChild(b);
  });
  const ul = $("mistakeList"); ul.innerHTML = "";
  if (!list.length) ul.appendChild(nEl("li", "muted small", "No mistakes yet. Log one above after a wrong try. Each one saves you marks later!"));
  list.filter(m => !NB.filter || splitTag(m.body).tag === NB.filter).forEach(m => ul.appendChild(mistakeRow(m)));
}

function mistakeRow(m) {
  const li = nEl("li"), main = nEl("div", "nbmain"), { tag, text } = splitTag(m.body);
  const line = nEl("div");
  if (tag) line.append(nEl("span", "tagmark", tag), document.createTextNode(" "));
  line.appendChild(nEl("b", "", text));
  main.appendChild(line);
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
    try { await api("/api/dsa/mistakes/" + m.id, { method: "DELETE" }); paintMistakes(NB.list.filter(x => x.id !== m.id)); }
    catch (e) { del.textContent = "✕"; $("mistakeMsg").className = "small err"; $("mistakeMsg").textContent = e.message; }
  };
  li.append(main, del);
  return li;
}

async function logGeneralMistake(e) {
  e.preventDefault();
  const inp = $("mistakeIn"), msg = $("mistakeMsg"), btn = $("mistakeForm").querySelector("button[type=submit]"), text = inp.value.trim();
  if (text.length < 3) { msg.className = "small err"; msg.textContent = "Write the mistake in a few words."; inp.focus(); return; }
  const body = ((NB.tag ? `[${NB.tag}] ` : "") + text).slice(0, 300);
  btn.disabled = true;
  try {
    const r = await api("/api/dsa/mistakes", { method: "POST", body: JSON.stringify({ body }) });
    inp.value = ""; inp.dispatchEvent(new Event("input")); NB.tag = ""; paintTagPicker();
    msg.className = "small okt"; msg.textContent = "✓ Logged. Read your notebook before the next test!";
    NB.filter = ""; paintMistakes([r.mistake, ...NB.list]);
    if (r.xp_earned) { floatXP(btn, r.xp_earned); me.progress = r.progress; paintTop(); if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 700); }
  } catch (err) { msg.className = "small err"; msg.textContent = err.message; }
  finally { btn.disabled = false; }
}

/* ---------- 🃏 Quick review: flip through my mistakes like flash cards ---------- */
function startReview() {
  const pool = NB.list.filter(m => !NB.filter || splitTag(m.body).tag === NB.filter);
  const cards = pool.slice().sort(() => Math.random() - 0.5).slice(0, 10);
  const R = { cards, i: 0, caught: 0, tricky: [] };
  const box = $("flipBox"); box.classList.remove("hidden"); $("mistakeList").classList.add("hidden"); $("reviewBtn").classList.add("hidden");
  const stop = () => { box.classList.add("hidden"); box.innerHTML = ""; $("mistakeList").classList.remove("hidden"); $("reviewBtn").classList.toggle("hidden", NB.list.length < 2); };
  const card = () => {
    box.innerHTML = "";
    if (R.i >= R.cards.length) return finish();
    const m = R.cards[R.i], { tag, text } = splitTag(m.body);
    const top = nEl("div", "row between");
    top.append(nEl("span", "muted small", `Card ${R.i + 1} of ${R.cards.length}`), Object.assign(nEl("button", "link small", "Stop"), { onclick: stop }));
    const bar = nEl("div", "pbar"); const fill = nEl("i"); bar.appendChild(fill);
    requestAnimationFrame(() => { fill.style.width = (R.i / R.cards.length * 100) + "%"; });
    const face = nEl("div", "flipcard");
    if (tag) face.appendChild(nEl("span", "tagmark", tag));
    face.appendChild(nEl("p", "qprompt", text));
    if (m.title) face.appendChild(nEl("p", "muted small", "From: " + m.title));
    const q = nEl("p", "", "Would you catch this mistake now?");
    const btns = nEl("div", "row");
    const yes = nEl("button", "primary", "✓ Yes, I'd catch it"), no = nEl("button", "", "🔁 Still tricky");
    yes.onclick = () => { R.caught++; floatXP(yes, 0, "✓ Nice!", ""); setTimeout(() => { R.i++; card(); }, 450); };
    no.onclick = () => { R.tricky.push(m); R.i++; card(); };
    btns.append(yes, no);
    box.append(top, bar, face, q, btns);
    yes.focus();
  };
  const finish = () => {
    const n = R.cards.length;
    const head = nEl("p", "qprompt", R.caught === n ? `🏆 ${n} of ${n} caught. You're test-ready!` : `✓ Reviewed ${n}. ${R.caught} caught, ${R.tricky.length} still tricky.`);
    box.appendChild(head);
    if (R.tricky.length) {
      box.appendChild(nEl("p", "small", "Read these 2 times before your next test:"));
      const ul = nEl("ul", "kplist"); R.tricky.forEach(m => ul.appendChild(nEl("li", "", splitTag(m.body).text))); box.appendChild(ul);
    }
    box.appendChild(nEl("p", "muted small", "⏭ Tomorrow: review again and see if the tricky ones stick."));
    const again = nEl("button", "", "🔁 Review again"), done = nEl("button", "primary", "✓ Done");
    again.onclick = startReview; done.onclick = stop;
    const row = nEl("div", "row"); row.append(done, again); box.appendChild(row);
    try { localStorage.setItem("nb:lastReview", new Date().toISOString().slice(0, 10)); } catch { /* private mode: fine */ }
  };
  card();
}

/* ---------- 🔁 missed in revision (from the Revise page): grouped by problem ---------- */
function paintMissed(list) {
  const ul = $("missedList"); ul.innerHTML = "";
  const by = {};
  list.forEach(m => { (by[m.title] = by[m.title] || { pattern: m.pattern, day: m.created_at, points: [] }).points.includes(m.point) || by[m.title].points.push(m.point); });
  const titles = Object.keys(by);
  $("nbMissCount").textContent = titles.length ? `${list.length} points · ${titles.length} problem${titles.length > 1 ? "s" : ""}` : "";
  if (!titles.length) { ul.appendChild(nEl("li", "muted small", "Nothing yet. When you revise on the DSA page, the points you forget land here.")); return; }
  titles.forEach(t => {
    const li = nEl("li"), main = nEl("div", "nbmain");
    main.append(nEl("b", "", t), nEl("div", "muted small", `${by[t].pattern} · ${shortDay(by[t].day)}`));
    const pts = nEl("ul", "kpmarks"); by[t].points.forEach(p => pts.appendChild(nEl("li", "miss", "✗ " + p)));
    main.appendChild(pts); li.appendChild(main); ul.appendChild(li);
  });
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
function patternProgress(nb) {
  const total = nb.patterns.reduce((a, t) => a + t.patterns.length, 0);
  $("nbPCount").textContent = `${nb.pattern_notes} of ${total} written`;
  requestAnimationFrame(() => { $("nbPBar").style.width = (total ? nb.pattern_notes / total * 100 : 0) + "%"; });
}

function makePatternRow(p, nb) {
  const key = "p:" + p.id, det = nEl("details", "topic nbpat");
  det.dataset.patKey = key;
  det.open = NB.open.has(key);
  const sum = nEl("summary");
  const mark = nEl("span", "small " + (p.note ? "okt" : "muted"), p.note ? "✓ written" : "✏️ write");
  sum.append(nEl("b", "", p.name), mark);
  det.addEventListener("notesaved", (e) => {
    if (!!p.note === e.detail.has) return;
    p.note = e.detail.has ? "x" : ""; nb.pattern_notes += e.detail.has ? 1 : -1;
    mark.className = "small " + (p.note ? "okt" : "muted"); mark.textContent = p.note ? "✓ written" : "✏️ write";
    patternProgress(nb);
    if (e.detail.has) floatXP(mark, 0, "📒 Pattern noted!", "");
  });
  det.appendChild(sum);
  det.ontoggle = () => {
    if (!det.open) { NB.open.delete(key); return; }
    NB.open.add(key);
    if (!det.querySelector(".notebox")) {
      NOTES.vals[key] = p.note;
      det.appendChild(noteEditor(key, "What every problem of this pattern has in common", "Tap a chip above, or just write, e.g.\n- when: need counts? use a map\n- trick: count first, then check\n- example: Valid Anagram\n- trap: different lengths", { big: true }));
    }
    const ta = det.querySelector("textarea"); if (ta) ta.focus();
  };
  return det;
}

function paintPatterns(nb) {
  NB.data = nb;
  patternProgress(nb);
  const box = $("patternList"); box.innerHTML = "";
  nb.patterns.forEach(t => {
    box.appendChild(nEl("p", "label pat", t.topic));
    t.patterns.forEach(p => box.appendChild(makePatternRow(p, nb)));
  });
}

function addCustomPattern(e) {
  e.preventDefault();
  const inp = $("newPatternIn"), name = inp.value.trim().replace(/\s+/g, " ");
  if (!name || !NB.data) { inp.focus(); return; }
  const existing = NB.data.patterns.flatMap(t => t.patterns).find(p => p.name.toLowerCase() === name.toLowerCase());
  if (existing) {
    const key = "p:" + existing.id;
    NB.open.add(key);
    const det = $("patternList").querySelector(`details[data-pat-key="${key}"]`);
    if (det) { det.open = true; det.scrollIntoView({ behavior: "smooth", block: "center" }); }
    inp.value = "";
    return;
  }
  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 56);
  if (!slug) { inp.focus(); return; }
  const pid = "cu-" + slug, pat = { id: pid, name, note: "" };
  let sec = NB.data.patterns.find(t => t.topic === "My patterns");
  if (!sec) {
    sec = { topic: "My patterns", patterns: [] };
    NB.data.patterns.push(sec);
    $("patternList").appendChild(nEl("p", "label pat", "My patterns"));
  }
  sec.patterns.push(pat);
  NB.open.add("p:" + pid);
  const det = makePatternRow(pat, NB.data);
  $("patternList").appendChild(det);
  det.ontoggle();
  patternProgress(NB.data);
  inp.value = "";
  det.scrollIntoView({ behavior: "smooth", block: "center" });
}

document.addEventListener("DOMContentLoaded", () => {
  $("mistakeForm").onsubmit = logGeneralMistake;
  $("addPatternForm").onsubmit = addCustomPattern;
  paintTagPicker();
  const mi = $("mistakeIn"); autoGrow(mi);
  mi.addEventListener("input", () => { const n = mi.value.length; $("mistakeCount").textContent = n ? `${n} / 300` : "Tip: Ctrl + Enter logs it"; });
  mi.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("mistakeForm").requestSubmit(); });
  $("reviewBtn").onclick = startReview;
  $("nbSignup").onclick = () => openAuth("signup", "home");
  $("nbLogin").onclick = () => openAuth("login", "home");
});
