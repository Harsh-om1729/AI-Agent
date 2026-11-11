/* Sheet Tracker: tick off problems in "Our sheet" or "My Sheet" (pasted links: LeetCode, GFG, Striver...).
   Uses helpers from app.js: $, api, me, show, setNav, paintTop, openAuth, floatXP, confetti, levelUp;
   and openQuestion from questions.js. */

const SHEET = { pick: "ours", st: "all", diff: "", q: "", data: null, open: new Set() };
const ST_LABEL = { todo: "To do", done: "Done", revise: "Revise" };

function loadPrefs() {
  try { Object.assign(SHEET, JSON.parse(localStorage.getItem("sheetPrefs") || "{}")); } catch (e) {}
  SHEET.open = new Set();
}
function savePrefs() {
  try { localStorage.setItem("sheetPrefs", JSON.stringify({ pick: SHEET.pick, st: SHEET.st, diff: SHEET.diff })); } catch (e) {}
}

function goSheet() {
  paintTop(); setNav("sheet"); show("sheetPage");
  if (SHEET.pick === "mine" && !me) SHEET.pick = "ours";
  $("sheetPick").value = SHEET.pick; $("sheetDiff").value = SHEET.diff;
  document.querySelectorAll(".fchip").forEach(b => b.setAttribute("aria-pressed", b.dataset.st === SHEET.st));
  loadSheet();
}

async function loadSheet() {
  $("addBox").classList.toggle("hidden", SHEET.pick !== "mine");
  $("sheetCredit").textContent = {
    ours: "Problem titles and links go to LeetCode. Questions on our site are written by us.",
    striver: "Problem list and order by Striver (takeuforward.org). Solve each one on its own site, then tick it here.",
    mine: "We save only the title and link. Tick it here after you solve it on that site.",
  }[SHEET.pick];
  $("sheetList").innerHTML = '<p class="muted small">Loading…</p>';
  try {
    SHEET.data = await api(`/api/dsa/sheets/${SHEET.pick}`);
    if (SHEET.pick === "mine") fillTopicChoices(SHEET.data.topic_choices);
    if (!SHEET.open.size) {     // open the first topic that still has work in it
      const t = SHEET.data.topics.find(t => t.done < t.total) || SHEET.data.topics[0];
      if (t) SHEET.open.add(t.name);
    }
    paintSheet();
  } catch (e) {
    if (e.status === 401) { openAuth("login", "sheet"); return; }
    $("sheetList").innerHTML = ""; $("sheetEmpty").textContent = "Couldn't load the sheet. " + e.message;
  }
}

function fillTopicChoices(choices) {
  const sel = $("addTopic"), keep = sel.value;
  sel.innerHTML = "";
  choices.forEach(c => { const o = document.createElement("option"); o.textContent = c; sel.appendChild(o); });
  if (keep && choices.includes(keep)) sel.value = keep;
}

function matches(it) {
  if (SHEET.st !== "all" && it.status !== SHEET.st) return false;
  if (SHEET.diff && it.difficulty !== SHEET.diff) return false;
  const q = SHEET.q.trim().toLowerCase();
  return !q || it.title.toLowerCase().includes(q) || (it.pattern || "").toLowerCase().includes(q) || it.topic.toLowerCase().includes(q);
}

function paintSummary() {
  const d = SHEET.data;
  $("sheetRevise").textContent = d.revise ? `🔁 ${d.revise} to revise` : "";
  paintTracker(d);     // tracker.js: ring, topics, this week, next problem
}

function paintSheet() {
  const d = SHEET.data, box = $("sheetList");
  paintSummary(); box.innerHTML = "";
  let shown = 0;
  d.topics.forEach(t => {
    const items = t.items.filter(matches);
    if (!items.length) return;
    shown += items.length;
    const det = document.createElement("details"); det.className = "topic";
    det.open = SHEET.open.has(t.name) || !!SHEET.q.trim() || SHEET.st !== "all";
    det.ontoggle = () => { det.open ? SHEET.open.add(t.name) : SHEET.open.delete(t.name); };
    const sum = document.createElement("summary");
    const name = document.createElement("b"); name.textContent = t.name;
    const cnt = document.createElement("span"); cnt.className = "muted small tcount"; cnt.textContent = `${t.done}/${t.total}`;
    const bar = document.createElement("div"); bar.className = "pbar"; const fill = document.createElement("i"); bar.appendChild(fill);
    sum.append(name, cnt, bar); det.appendChild(sum);
    requestAnimationFrame(() => { fill.style.width = (t.total ? t.done / t.total * 100 : 0) + "%"; });
    const ul = document.createElement("ul"); ul.className = "slist";
    items.forEach(it => ul.appendChild(sheetRow(it, t, det)));
    det.appendChild(ul); box.appendChild(det);
  });
  $("sheetEmpty").textContent = shown ? "" : (d.total
    ? "Nothing matches. Try another filter."
    : (SHEET.pick === "mine" ? "Your sheet is empty. Paste a problem link above to start." : "No problems yet."));
}

function smallBtn(text, label) {
  const b = document.createElement("button"); b.className = "link small sbtn"; b.textContent = text;
  if (label) b.setAttribute("aria-label", label);
  return b;
}

function sheetRow(it, topic, det) {
  const li = document.createElement("li"); li.className = "srow " + it.status; li.dataset.key = it.key;
  const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = it.status === "done";
  cb.setAttribute("aria-label", `Mark ${it.title} done`);
  if (it.auto) cb.title = "Solved on our site";
  const main = document.createElement("div"); main.className = "smain";

  const top = document.createElement("div"); top.className = "stop";
  const title = document.createElement("span"); title.className = "stitle"; title.textContent = it.title;
  const badge = document.createElement("span");
  if (it.difficulty) { badge.className = "badge " + it.difficulty.toLowerCase(); badge.textContent = it.difficulty; }
  top.append(title, badge);

  const acts = document.createElement("div"); acts.className = "sacts";
  if (it.pattern) { const p = document.createElement("span"); p.className = "muted small"; p.textContent = it.pattern; acts.appendChild(p); }
  if (it.auto) { const a = document.createElement("span"); a.className = "small okt"; a.textContent = "✓ solved here"; acts.appendChild(a); }
  const rev = smallBtn(it.status === "revise" ? "🔁 Revising" : "🔁 Revise", `Mark ${it.title} for revision`);
  rev.setAttribute("aria-pressed", it.status === "revise");
  const noteB = smallBtn(it.note ? "📝 Note •" : "📝 Note", `Note for ${it.title}`);
  acts.append(rev, noteB);
  if (it.question_id) {
    const solve = smallBtn("▶ Solve here"); solve.onclick = () => openQuestion(it.question_id, solve); acts.appendChild(solve);
  }
  if (it.url) {
    const a = document.createElement("a"); a.className = "small sbtn"; a.href = it.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    const site = siteOf(it.url); a.textContent = site + " ↗"; a.setAttribute("aria-label", `Open ${it.title} on ${site}`); acts.appendChild(a);
  }
  if (SHEET.pick === "mine") {
    const del = smallBtn("✕", `Remove ${it.title}`); del.classList.add("sdel");
    del.onclick = () => removeItem(it, del); acts.appendChild(del);
  }
  main.append(top, acts);

  const noteBox = document.createElement("div"); noteBox.className = "snote hidden";
  const ta = document.createElement("textarea"); ta.rows = 2; ta.maxLength = 1000; ta.value = it.note;
  ta.placeholder = "Your trick in one line, e.g. 'count letters with a map'"; ta.setAttribute("aria-label", `Note for ${it.title}`);
  const save = document.createElement("button"); save.textContent = "Save note";
  const msg = document.createElement("span"); msg.className = "muted small";
  const nrow = document.createElement("div"); nrow.className = "row"; nrow.style.marginTop = "6px"; nrow.append(save, msg);
  noteBox.append(ta, nrow); main.appendChild(noteBox);

  cb.onchange = () => setStatus(it, topic, cb.checked ? "done" : "todo", cb, det);
  rev.onclick = () => setStatus(it, topic, it.status === "revise" ? "todo" : "revise", rev, det);
  noteB.onclick = () => { if (!me) { openAuth("signup", "sheet"); return; } noteBox.classList.toggle("hidden"); if (!noteBox.classList.contains("hidden")) ta.focus(); };
  save.onclick = async () => {
    save.disabled = true; msg.textContent = "Saving…";
    try {
      const r = await api("/api/dsa/progress", { method: "POST", body: JSON.stringify({ key: it.key, note: ta.value }) });
      it.note = r.note; noteB.textContent = it.note ? "📝 Note •" : "📝 Note"; msg.textContent = "Saved ✓";
      setTimeout(() => noteBox.classList.add("hidden"), 700);
    } catch (e) { msg.textContent = e.message; }
    finally { save.disabled = false; }
  };

  li.append(cb, main);
  return li;
}

async function setStatus(it, topic, status, el, det) {
  if (!me) { openAuth("signup", "sheet"); paintSheet(); return; }
  const was = it.status, wasAuto = it.auto;
  apply(it, topic, status, false); paintSheet();
  try {
    const r = await api("/api/dsa/progress", { method: "POST", body: JSON.stringify({ key: it.key, status }) });
    me.progress = r.progress; paintTop();
    const row = [...document.querySelectorAll(".srow input")].find(x => x.getAttribute("aria-label") === `Mark ${it.title} done`) || $("trkTitle");
    if (r.xp_earned) floatXP(row, r.xp_earned);
    else if (status === "done" && r.capped) floatXP(row, 0, "Saved ✓ (daily tick XP used up)");
    else if (status === "done") floatXP(row, 0, "✓ Done");
    if (status === "done" && topic.done === topic.total) { confetti(70); floatXP(row, 0, `🏆 ${topic.name} complete!`, "big"); }
    if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 700);
  } catch (e) {
    apply(it, topic, was, wasAuto); paintSheet();
    if (e.status === 401) { me = null; paintTop(); openAuth("login", "sheet"); }
    else $("sheetEmpty").textContent = e.message;
  }
}

/* Update counts locally so the tick feels instant. */
function apply(it, topic, status, auto) {
  const d = SHEET.data, wasDone = it.status === "done", nowDone = status === "done";
  topic.done += nowDone - wasDone; d.done += nowDone - wasDone;
  d.revise += (status === "revise") - (it.status === "revise");
  if (d.week && d.week.length) { const t = d.week[d.week.length - 1]; t.done = Math.max(0, t.done + nowDone - wasDone); }   // today's bar
  it.status = status; it.auto = auto;
}

async function removeItem(it, btn) {
  if (btn.dataset.armed !== "1") {     // tap twice to remove (no browser pop-ups)
    btn.dataset.armed = "1"; btn.textContent = "Remove?";
    setTimeout(() => { btn.dataset.armed = ""; btn.textContent = "✕"; }, 3000);
    return;
  }
  try { await api(`/api/dsa/sheets/mine/${it.id}`, { method: "DELETE" }); loadSheet(); }
  catch (e) { $("sheetEmpty").textContent = e.message; }
}

/* Short site name for the link button, read from the link itself. */
const SITE_NAMES = [["leetcode.com", "LeetCode"], ["geeksforgeeks.org", "GFG"], ["takeuforward.org", "Striver"], ["codeforces.com", "Codeforces"],
  ["codechef.com", "CodeChef"], ["hackerrank.com", "HackerRank"], ["interviewbit.com", "InterviewBit"], ["naukri.com", "Code360"]];
function siteOf(url) {
  let h = ""; try { h = new URL(url).hostname; } catch (e) {}
  const hit = SITE_NAMES.find(([d]) => h === d || h.endsWith("." + d));
  return hit ? hit[1] : "Open";
}

async function addLinks() {
  const msg = $("addMsg"), btn = $("addBtn");
  if (!$("addLinks").value.trim()) { msg.className = "small err"; msg.textContent = "Paste at least one problem link."; return; }
  btn.disabled = true; msg.className = "small"; msg.textContent = "Adding…";
  try {
    const r = await api("/api/dsa/sheets/mine", { method: "POST", body: JSON.stringify({
      links: $("addLinks").value, topic: $("addTopic").value, difficulty: $("addDiff").value }) });
    const bits = [`✓ Added ${r.added}`];
    if (r.already_there) bits.push(`${r.already_there} already there`);
    if (r.not_supported) bits.push(`${r.not_supported} skipped (not a problem link we know)`);
    if (r.full) bits.push("your sheet is full");
    msg.className = "small " + (r.added ? "okt" : "muted"); msg.textContent = bits.join(" · ");
    $("addLinks").value = "";
    SHEET.open.add($("addTopic").value);
    await loadSheet();
  } catch (e) { msg.className = "small err"; msg.textContent = e.message; }
  finally { btn.disabled = false; }
}

document.addEventListener("DOMContentLoaded", () => {
  loadPrefs();
  $("tabBank").onclick = () => { location.hash = "#dsa"; };
  $("tabSheet").onclick = () => { location.hash = "#sheet"; };
  $("sheetPick").onchange = () => {
    if ($("sheetPick").value === "mine" && !me) { $("sheetPick").value = "ours"; openAuth("signup", "sheet"); return; }
    SHEET.pick = $("sheetPick").value; SHEET.open = new Set(); savePrefs(); loadSheet();
  };
  $("sheetDiff").onchange = () => { SHEET.diff = $("sheetDiff").value; savePrefs(); if (SHEET.data) paintSheet(); };
  $("sheetSearch").oninput = () => { SHEET.q = $("sheetSearch").value; if (SHEET.data) paintSheet(); };
  document.querySelectorAll(".fchip").forEach(b => b.onclick = () => {
    SHEET.st = b.dataset.st; savePrefs();
    document.querySelectorAll(".fchip").forEach(x => x.setAttribute("aria-pressed", x === b));
    if (SHEET.data) paintSheet();
  });
  $("addBtn").onclick = addLinks;
});
