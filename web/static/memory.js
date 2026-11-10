/* 🔁 Revise (DSA.md): "Solve anywhere, revise here."
   Today (due problems + time), My memory (in memory / fading / forgotten), Add a problem (search → I solved this → rating),
   custom problems, My problems, first-day checklist, and the revise screen (write the approach, or 30-second recall).
   📊 Topics (replaces the old Sheet tracker): progress per topic and level; tap a topic to filter Add + My problems.
   Uses $, api, me, show, setNav, paintTop, openAuth, floatXP, levelUp, confetti, esc from app.js; makeSteps from app.js. */

const MEM = { list: [], mine: [], search: "", pick: null, timer: null, ticked: new Set(), filter: "", topic: "", level: "" };
const NEW_TOPIC = "__new", NEW_PATTERN = "__new";
const RATINGS = [["easy", "😎 Easy"], ["hints", "💡 Took hints"], ["struggled", "😓 Struggled"]];
const MEM_LABEL = { in_memory: ["🟢", "in memory"], fading: ["🟡", "fading"], forgotten: ["🔴", "forgotten"] };
const GAPS = [1, 3, 7, 15, 30];

function memEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
const dayName = (iso) => {
  const d = new Date(iso + "T00:00:00"), t = new Date(); t.setHours(0, 0, 0, 0);
  const n = Math.round((d - t) / 864e5);
  return n <= 0 ? "today" : n === 1 ? "tomorrow" : n < 7 ? "in " + n + " days" : d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
};
const diffBadge = (d) => { const b = memEl("span", "badge " + (d || "").toLowerCase(), d || ""); return b; };
function gotXP(el, r) {
  if (!r || !r.xp_earned) return;
  floatXP(el, r.xp_earned);
  if (r.progress) { me.progress = r.progress; paintTop(); }
  if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 800);
}

/* ---------- the page ---------- */
/* old "#sheet" links (the Sheet tracker lives inside Revise now as 📊 Topics) */
function goSheet() { goMem(); setTimeout(() => $("memTopics").scrollIntoView({ behavior: "smooth", block: "start" }), 400); }
async function goMem() {
  paintTop(); setNav("dsa"); show("memPage");
  $("memGuest").classList.toggle("hidden", !!me); $("memPage").classList.toggle("guest", !me);
  ["memToday", "memStats", "memMine", "memOnboard"].forEach(id => $(id).classList.add("hidden"));
  loadProblems();                                 // anyone can browse the list
  if (!me) return;
  try {
    const [t, mine] = await Promise.all([api("/api/today"), api("/api/my/problems")]);
    MEM.mine = mine.problems;
    if (!t.total) { openOnboarding(); return; }
    paintToday(t); paintMine(); paintTopics(); loadDashboard(); loadSettings();
  } catch (e) {
    if (e.status === 401) { me = null; goMem(); return; }
    $("memToday").classList.remove("hidden"); $("dueList").innerHTML = ""; $("dueList").appendChild(memEl("li", "err small", e.message));
  }
}

/* ---------- 📅 Today ---------- */
function paintToday(t) {
  $("memToday").classList.remove("hidden");
  const n = t.due.length, all = n + t.done_today;
  $("todayHead").textContent = n ? `📅 Today: ${n} problem${n > 1 ? "s" : ""}, ${t.minutes} minutes` : t.done_today ? "📅 Today: all done ✓" : "📅 Today";
  $("todayMeta").textContent = t.waiting ? `+${t.waiting} more waiting (cap ${t.cap})` : t.done_today ? `${t.done_today} done` : "";
  const r = $("remindLine"); r.classList.toggle("hidden", !t.reminder || !n); if (t.reminder) r.textContent = "🤔 " + t.reminder.title;
  requestAnimationFrame(() => { $("todayBar").style.width = (all ? t.done_today / all * 100 : 0) + "%"; });
  const ul = $("dueList"); ul.innerHTML = "";
  (n ? t.due : t.bonus ? [t.bonus] : []).forEach(c => ul.appendChild(dueRow(c, !n)));
  const end = $("todayEnd"); end.innerHTML = "";
  if (!n && t.done_today) {
    const box = memEl("div", "teaser");
    box.append(memEl("b", "", `🎉 Done for today! ${t.done_today} revised.`),
      memEl("div", "muted small", t.next ? `⏭ Next: ${t.next.count} problem${t.next.count > 1 ? "s" : ""} ${dayName(t.next.day)}. Keep the streak!` : "Add more problems you solved to keep growing."));
    end.appendChild(box);
    if (!MEM.cheered) { MEM.cheered = true; confetti(40); }
  } else if (!n && t.bonus) {
    end.appendChild(memEl("p", "muted small", "Nothing due today. This one is closest to being forgotten: one quick check keeps it fresh."));
  }
}

function dueRow(c, bonus) {
  const li = memEl("li", "duerow" + (bonus ? " bonus" : "")), main = memEl("div", "nbmain");
  const top = memEl("div", "row"); top.style.gap = "8px";
  top.append(memEl("b", "", c.title), diffBadge(c.difficulty));
  main.append(top, memEl("div", "muted small", `${MEM_LABEL[c.memory][0]} ${c.pattern || c.topic} · box ${c.box}${c.custom ? " · yours" : ""}`));
  const acts = memEl("div", "dueacts");
  const w = memEl("button", "primary", "✍️ Write it"); w.onclick = () => openRevise(c.id, "write");
  acts.appendChild(w);
  if (!c.custom) { const q = memEl("button", "", "⚡ 30 sec"); q.title = "Busy? Pick the pattern and time"; q.onclick = () => openRevise(c.id, "recall"); acts.appendChild(q); }
  li.append(main, acts);
  return li;
}

/* ---------- 🧠 My memory ---------- */
async function loadDashboard() {
  try {
    const d = await api("/api/dashboard");
    $("memStats").classList.remove("hidden");
    $("memTotal").textContent = `${d.total} problems · 🔥 ${d.streak.current}-day streak`;
    [["mIn", d.in_memory], ["mFade", d.fading], ["mGone", d.forgotten]].forEach(([id, n]) => countTo($(id), n));
    const w = $("memWeak"); w.innerHTML = "";
    if (d.weak.length) {
      w.appendChild(memEl("p", "label", "You keep forgetting"));
      d.weak.forEach(x => {
        const row = memEl("div", "weakrow");
        const n = x.forgotten + x.fading;
        row.append(memEl("b", "", x.pattern), memEl("span", "muted small", `${n} problem${n === 1 ? "" : "s"}` + (x.forgot_times ? ` · forgot ${x.forgot_times}×` : "")));
        w.appendChild(row);
      });
    }
    const wk = $("memWeek"); wk.innerHTML = "";
    const max = Math.max(1, ...d.week.last7.map(x => x.count));
    const bars = memEl("div", "minibars");
    d.week.last7.forEach(x => { const col = memEl("div", "mb"); const bar = memEl("i"); bar.style.height = (x.count / max * 100) + "%"; bar.title = `${x.count} revised`; col.append(bar, memEl("span", "", x.label)); bars.appendChild(col); });
    wk.append(bars, memEl("p", "small", d.week.revised ? `This week: ${d.week.revised} revised · ${d.week.remembered_pct}% remembered` : "This week: nothing revised yet. Start with Today ☝️"));
  } catch (e) { /* the dashboard is extra: Today still works */ }
}
function countTo(el, n) { const t0 = performance.now(); const tick = (t) => { const k = Math.min(1, (t - t0) / 600); el.textContent = Math.round(n * k); if (k < 1) requestAnimationFrame(tick); }; requestAnimationFrame(tick); }

/* ---------- ➕ add a problem ---------- */
async function loadProblems() {
  try {
    const r = await api("/api/problems");          // all 50: small enough to filter here
    MEM.list = MEM.all = r.problems; paintProblems(); paintTopics();
  } catch (e) { $("probList").innerHTML = ""; $("probList").appendChild(memEl("li", "err small", e.message)); }
}

const matchesSearch = (p) => {
  const words = MEM.search.toLowerCase().split(/\s+/).filter(Boolean), hay = `${p.title} ${p.topic} ${p.pattern}`.toLowerCase();
  return words.every(w => hay.includes(w));
};
const inFilters = (p) => (!MEM.topic || p.topic === MEM.topic) && (!MEM.level || p.difficulty === MEM.level);

function paintProblems() {
  const ul = $("probList"); ul.innerHTML = "";
  const filtered = MEM.search || MEM.topic || MEM.level;
  const hits = MEM.list.filter(p => inFilters(p) && matchesSearch(p));
  $("addCount").textContent = filtered ? `${hits.filter(p => p.added).length} of ${hits.length} added` : `${MEM.list.length} popular problems`;
  const shown = filtered ? hits.slice(0, 60) : hits.filter(p => !p.added).slice(0, 6);
  paintFilterLine("addFilter");
  if (!shown.length) {
    const msg = MEM.search ? "Not found. Add it below as your own ⤵"
      : MEM.topic ? `None from our list in "${MEM.topic}". Add your own below ⤵` : "You've added every problem in our list 🏆";
    ul.appendChild(memEl("li", "muted small", msg));
  }
  shown.forEach(p => ul.appendChild(problemRow(p)));
}

/* "Showing: Dynamic Programming · Medium  ✕ clear" above a list, when a topic or level is picked */
function paintFilterLine(id) {
  const box = $(id); box.innerHTML = "";
  const parts = [MEM.topic, MEM.level].filter(Boolean);
  box.classList.toggle("hidden", !parts.length);
  if (!parts.length) return;
  const clear = memEl("button", "link small", "✕ show all"); clear.onclick = () => setTopicFilter("", "");
  box.append(memEl("span", "small", "Showing: "), memEl("mark", "small", parts.join(" · ")), clear);
}

function setTopicFilter(topic, level) {
  MEM.topic = topic; MEM.level = level;
  paintTopics(); paintProblems(); if (me && MEM.mine) paintMine();
  if (topic && $("cTopic").value === "") { $("cTopic").value = topic; }
}

/* ---------- 📊 Topics: the old Sheet tracker, inside Revise ---------- */
function allTopics() {
  const ours = [...new Set(MEM.list.map(p => p.topic))];                       // our order (by problem number)
  const own = [...new Set((MEM.mine || []).filter(p => p.custom).map(p => p.topic))].filter(t => !ours.includes(t)).sort();
  return ours.concat(own);
}

function paintTopics() {
  const card = $("memTopics");
  if (!MEM.list.length) { card.classList.add("hidden"); return; }
  card.classList.remove("hidden");
  const mine = me ? (MEM.mine || []) : [];
  const custom = mine.filter(p => p.custom);
  const done = MEM.list.filter(p => p.added).length;
  $("topicSum").textContent = me ? `${done} of ${MEM.list.length} done` + (custom.length ? ` · ${custom.length} of your own` : "") : `${MEM.list.length} problems`;

  // Easy / Medium / Hard: tap to filter
  const lv = $("lvlRow"); lv.innerHTML = "";
  ["Easy", "Medium", "Hard"].forEach(L => {
    const ps = MEM.list.filter(p => p.difficulty === L && (!MEM.topic || p.topic === MEM.topic));
    if (!ps.length) return;
    const b = memEl("button", "lvlchip " + L.toLowerCase());
    b.append(memEl("span", "", L), memEl("b", "", ` ${ps.filter(p => p.added).length}/${ps.length}`));
    b.setAttribute("aria-pressed", MEM.level === L);
    b.onclick = () => setTopicFilter(MEM.topic, MEM.level === L ? "" : L);
    lv.appendChild(b);
  });

  // the topic that needs you most: most problems fading or forgotten
  const weak = {};
  mine.filter(p => p.memory !== "in_memory").forEach(p => { weak[p.topic] = (weak[p.topic] || 0) + 1; });
  const [wt, wn] = Object.entries(weak).sort((a, b) => b[1] - a[1])[0] || [];
  const f = $("topicFocus"); f.classList.toggle("hidden", !wt); f.innerHTML = "";
  if (wt) {
    const go = memEl("button", "link small", "show them");
    go.onclick = () => setTopicFilter(wt, "");
    f.append(memEl("span", "", `🎯 Focus here: `), memEl("b", "", wt), memEl("span", "muted", ` · ${wn} fading or forgotten `), go);
  }

  const grid = $("topicGrid"); grid.innerHTML = "";
  allTopics().forEach(t => {
    const ours = MEM.list.filter(p => p.topic === t), own = custom.filter(p => p.topic === t);
    const total = ours.length + own.length, have = ours.filter(p => p.added).length + own.length;
    const mem = mine.filter(p => p.topic === t);
    const tile = memEl("button", "topictile" + (have && have === total ? " full" : ""));
    tile.setAttribute("aria-pressed", MEM.topic === t);
    tile.setAttribute("aria-label", `${t}: ${have} of ${total} done. Tap to show only ${t}.`);
    const bar = memEl("div", "pbar"), fill = memEl("i"); bar.appendChild(fill);
    requestAnimationFrame(() => { fill.style.width = (total ? have / total * 100 : 0) + "%"; });
    const dots = memEl("span", "small muted tdots");
    const n = (k) => mem.filter(p => p.memory === k).length;
    if (mem.length) dots.textContent = `🟢${n("in_memory")} 🟡${n("fading")} 🔴${n("forgotten")}`;
    else dots.textContent = ours.length ? "not started" : "";
    tile.append(memEl("b", "", t), memEl("span", "small", `${have}/${total}` + (own.length ? ` · ${own.length} yours` : "")), bar, dots);
    tile.onclick = () => { setTopicFilter(MEM.topic === t ? "" : t, ""); if (MEM.topic) $("memAdd").scrollIntoView({ behavior: "smooth", block: "start" }); };
    grid.appendChild(tile);
  });
  const add = memEl("button", "topictile newtopic");
  add.append(memEl("b", "", "➕ New topic"), memEl("span", "small muted", "e.g. Tries, Segment Tree"));
  add.onclick = () => {
    if (!me) { openAuth("signup", "dsa"); return; }
    $("customBox").open = true; $("cTopic").value = NEW_TOPIC; $("cTopicNew").classList.remove("hidden");
    $("customBox").scrollIntoView({ behavior: "smooth", block: "center" }); $("cTopicNew").focus();
  };
  grid.appendChild(add);
  paintTopicPicker();
  paintPatternPicker();
}

/* the topic dropdown in "Add your own": our topics + yours + "New topic…" */
function paintTopicPicker() {
  const sel = $("cTopic"), keep = sel.value;
  const opts = [["", "Topic (optional)"], ...allTopics().map(t => [t, t]), [NEW_TOPIC, "➕ New topic…"]];
  if (sel.options.length === opts.length && [...sel.options].every((o, i) => o.value === opts[i][0])) return;
  sel.innerHTML = "";
  opts.forEach(([v, label]) => { const o = document.createElement("option"); o.value = v; o.textContent = label; sel.appendChild(o); });
  sel.value = opts.some(([v]) => v === keep) ? keep : (MEM.topic || "");
}
function pickedTopic() {
  return $("cTopic").value === NEW_TOPIC ? $("cTopicNew").value.trim() : $("cTopic").value;
}

/* the pattern dropdown in "Add your own": our patterns + yours + "New pattern…" */
function allPatterns() {
  const seen = new Set(), out = [];
  for (const p of [...MEM.list.map(x => x.pattern), ...(MEM.mine || []).map(x => x.pattern).sort()]) {
    const clean = (p || "").trim();
    if (clean && !seen.has(clean.toLowerCase())) { seen.add(clean.toLowerCase()); out.push(clean); }
  }
  return out;
}
function paintPatternPicker() {
  const sel = $("cPattern"), keep = sel.value;
  const opts = [["", "Pattern (auto / optional)"], ...allPatterns().map(p => [p, p]), [NEW_PATTERN, "➕ New pattern…"]];
  if (sel.options.length === opts.length && [...sel.options].every((o, i) => o.value === opts[i][0])) return;
  sel.innerHTML = "";
  opts.forEach(([v, label]) => { const o = document.createElement("option"); o.value = v; o.textContent = label; sel.appendChild(o); });
  sel.value = opts.some(([v]) => v === keep) ? keep : "";
}
function pickedPattern() {
  return $("cPattern").value === NEW_PATTERN ? $("cPatternNew").value.trim() : $("cPattern").value;
}

/* "https://leetcode.com/problems/odd-even-linked-list/" -> "Odd Even Linked List" (we never open the link) */
function titleFromLink(link) {
  try {
    const parts = new URL(link).pathname.split("/").filter(x => x && !/^\d+$/.test(x) && !["problems", "problem", "contest", "description"].includes(x));
    const slug = parts[parts.length - 1] || "";
    return slug.replace(/[-_]+/g, " ").replace(/\b\w/g, c => c.toUpperCase()).trim();
  } catch (e) { return ""; }
}

function problemRow(p) {
  const li = memEl("li", "probrow"), main = memEl("div", "nbmain");
  const top = memEl("div", "row"); top.style.gap = "8px"; top.append(memEl("b", "", p.title), diffBadge(p.difficulty));
  main.append(top, memEl("div", "muted small", `${p.topic} · ${p.pattern}`));
  li.appendChild(main);
  if (p.added) { li.appendChild(memEl("span", "small okt", "✓ added")); return li; }
  const btn = memEl("button", "", "✓ I solved this");
  btn.onclick = () => {
    if (!me) { openAuth("signup", "dsa"); return; }
    const rate = memEl("div", "rate"); rate.appendChild(memEl("span", "small", "How did it go?"));
    RATINGS.forEach(([k, label]) => {
      const b = memEl("button", "tagchip", label);
      b.onclick = async () => {
        rate.querySelectorAll("button").forEach(x => x.disabled = true);
        try {
          const r = await api("/api/my/problems", { method: "POST", body: JSON.stringify({ problem_id: p.id, rating: k }) });
          gotXP(b, r); p.added = true; MEM.fresh = r.id;
          if (r.already) MEM.freshTag = "📌 already here";
          rate.replaceWith(memEl("span", "small okt", r.already
            ? `📌 Already in 📚 My problems. Your progress is kept. Next check ${dayName(r.due_on)}.`
            : `✓ Added to 📚 My problems. First check ${dayName(r.due_on)}.`));
          setTimeout(() => goMem(), 1400);
        } catch (e) { rate.querySelectorAll("button").forEach(x => x.disabled = false); rate.appendChild(memEl("span", "err small", e.message)); }
      };
      rate.appendChild(b);
    });
    btn.replaceWith(rate);
  };
  li.appendChild(btn);
  return li;
}

/* custom problem: link + title + 3-line approach -> key points (AI cleans their words) */
function paintCustomRate() {
  const box = $("cRate"); box.innerHTML = ""; box.appendChild(memEl("span", "small", "How did it go?"));
  RATINGS.forEach(([k, label]) => {
    const b = memEl("button", "tagchip", label); b.type = "button"; b.setAttribute("aria-pressed", String(MEM.pick === k));
    b.onclick = () => { MEM.pick = k; paintCustomRate(); }; box.appendChild(b);
  });
}
function clearCustom() {
  ["cTitle", "cLink", "cApproach", "cTopicNew", "cPatternNew"].forEach(id => $(id).value = "");
  $("cTopicNew").classList.add("hidden"); $("cPatternNew").classList.add("hidden");
  $("cPattern").value = "";
  MEM.pick = null; paintCustomRate();
}
const hostOf = link => { try { return new URL(link).hostname.replace(/^www\./, ""); } catch (e) { return "another site"; } };

/* It is already in My problems: keep the old one and its progress. */
function customAlready(msg, r) {
  MEM.fresh = r.id; MEM.freshTag = "📌 already here";
  msg.className = "small okt"; msg.textContent = `📌 “${r.title}” is already in 📚 My problems. Your progress is kept. Next check ${dayName(r.due_on)}.`;
  clearCustom(); setTimeout(() => goMem(), 2200);
}

/* It is one of OUR problems: offer the checked version instead. */
function customFromList(msg, r, rating) {
  msg.className = "small"; msg.textContent = `“${r.title}” is in our list, with checked key points. `;
  const add = memEl("button", "primary", `➕ Add ${r.title} from our list`);
  add.type = "button";
  add.onclick = async () => {
    add.disabled = true;
    try {
      const a = await api("/api/my/problems", { method: "POST", body: JSON.stringify({ problem_id: r.problem_id, rating }) });
      gotXP(add, a); MEM.fresh = a.id; if (a.already) MEM.freshTag = "📌 already here";
      msg.className = "small okt"; msg.textContent = `✓ Added to 📚 My problems. First check ${dayName(a.due_on)}.`;
      clearCustom(); setTimeout(() => goMem(), 1600);
    } catch (err) { add.disabled = false; msg.className = "small err"; msg.textContent = err.message; }
  };
  msg.appendChild(add);
}

/* Same title, different link (e.g. GFG vs LeetCode): maybe the same problem. The student decides. */
function customSameTitle(msg, r, rating) {
  msg.className = "small"; msg.textContent = "";
  const where = r.already ? "You already have" : "Our list already has";
  msg.append(memEl("span", "", `🤔 ${where} “${r.title}” (${hostOf(r.link)}). Is it the same problem? `));
  const yes = memEl("button", "primary", "Yes, same one"), no = memEl("button", "", "No, it's different");
  yes.type = no.type = "button";
  yes.onclick = () => r.already ? customAlready(msg, r) : customFromList(msg, r, rating);
  no.onclick = () => saveCustom({ preventDefault() {} }, true);
  const row = memEl("div", "row"); row.style.gap = "8px"; row.style.marginTop = "8px"; row.append(yes, no);
  msg.appendChild(row);
}

async function saveCustom(e, sameOk = false) {
  e.preventDefault();
  const msg = $("customMsg"), btn = $("customForm").querySelector("button[type=submit]");
  if (!me) { openAuth("signup", "dsa"); return; }
  const body = { title: $("cTitle").value.trim(), link: $("cLink").value.trim(), approach: $("cApproach").value.trim(), rating: MEM.pick, topic: pickedTopic(), pattern: pickedPattern(), same_ok: sameOk };
  const miss = $("cTopic").value === NEW_TOPIC && !body.topic ? "Write the new topic name, or pick one." : $("cPattern").value === NEW_PATTERN && !body.pattern ? "Write the new pattern name, or pick one." : !body.title ? "Write the title." : !/^https?:\/\//.test(body.link) ? "Paste the full link (https://...)." : body.approach.length < 10 ? "Write how you solved it, in 3 lines." : !body.rating ? "Tap how it went." : "";
  if (miss) { msg.className = "small err"; msg.textContent = miss; return; }
  btn.disabled = true; msg.className = "small muted"; msg.textContent = "Turning your words into key points…";
  try {
    const r = await api("/api/my/problems/custom", { method: "POST", body: JSON.stringify(body) });
    if (r.by === "title") return customSameTitle(msg, r, body.rating);
    if (r.already) return customAlready(msg, r);
    if (r.in_list) return customFromList(msg, r, body.rating);
    MEM.fresh = r.id;
    msg.className = "small okt"; msg.textContent = `✓ Added to 📚 My problems with ${r.card.key_points.length} key points. First check ${dayName(r.due_on)}.` + (r.ai ? "" : " (AI busy: we used your own lines.)");
    gotXP(btn, r);
    clearCustom();
    setTimeout(() => goMem(), 1600);
  } catch (err) { msg.className = "small err"; msg.textContent = err.message; }
  finally { btn.disabled = false; }
}

/* ---------- 📚 My problems ---------- */
function paintMine() {
  $("memMine").classList.remove("hidden");
  const ul = $("mineList"); ul.innerHTML = "";
  const fresh = MEM.fresh, freshTag = MEM.freshTag || "🆕 just added"; MEM.fresh = null; MEM.freshTag = null;
  paintFilterLine("mineFilterLine");
  const rows = MEM.mine.filter(p => ((!MEM.filter || p.memory === MEM.filter) && inFilters(p)) || p.id === fresh)
    .sort((a, b) => (b.id === fresh) - (a.id === fresh));          // the one just added goes on top
  if (!rows.length) ul.appendChild(memEl("li", "muted small", "None here."));
  let freshLi = null;
  rows.forEach(p => {
    const li = memEl("li", "probrow" + (p.id === fresh ? " fresh" : "")), main = memEl("div", "nbmain");
    if (p.id === fresh) freshLi = li;
    const top = memEl("div", "row"); top.style.gap = "8px"; top.append(memEl("b", "", p.title), diffBadge(p.difficulty));
    if (p.id === fresh) top.appendChild(memEl("mark", "small", freshTag));
    const [dot, word] = MEM_LABEL[p.memory];
    const meta = memEl("div", "muted small", `${dot} ${word} · box ${p.box} · next ${dayName(p.due_on)} · ${p.topic}${p.pattern ? " · " + p.pattern : ""}${p.custom ? " · yours" : ""}`);
    main.append(top, meta);
    if (p.custom) {
      const tag = memEl("button", "link small", "🏷 change topic");
      tag.onclick = () => { const box = topicChanger(p); tag.replaceWith(box); window.enhanceSelect && window.enhanceSelect(box.querySelector("select")); };
      main.appendChild(tag);
    }
    const go = memEl("button", "link small", "Revise now"); go.onclick = () => openRevise(p.id, "write");
    const del = memEl("button", "link small sdel", "✕"); del.setAttribute("aria-label", "Remove " + p.title);
    del.onclick = async () => {
      if (del.dataset.armed !== "1") { del.dataset.armed = "1"; del.textContent = "Remove?"; setTimeout(() => { del.dataset.armed = ""; del.textContent = "✕"; }, 3000); return; }
      try { await api("/api/my/problems/" + p.id, { method: "DELETE" }); MEM.mine = MEM.mine.filter(x => x.id !== p.id); paintMine(); loadDashboard(); } catch (e) { del.textContent = "✕"; }
    };
    li.append(main, go, del); ul.appendChild(li);
  });
  if (freshLi) requestAnimationFrame(() => freshLi.scrollIntoView({ behavior: "smooth", block: "center" }));
}

/* inline "move to topic" for the student's own problems */
function topicChanger(p) {
  const row = memEl("span", "row small"); row.style.gap = "6px";
  const sel = document.createElement("select"); sel.setAttribute("aria-label", "Move " + p.title + " to topic");
  [...allTopics(), NEW_TOPIC].forEach(t => { const o = document.createElement("option"); o.value = t; o.textContent = t === NEW_TOPIC ? "➕ New topic…" : t; sel.appendChild(o); });
  sel.value = p.topic;
  const inp = memEl("input", "hidden"); inp.maxLength = 40; inp.placeholder = "New topic"; inp.setAttribute("aria-label", "New topic name");
  const ok = memEl("button", "small", "Save"), msg = memEl("span", "small");
  sel.onchange = () => { inp.classList.toggle("hidden", sel.value !== NEW_TOPIC); if (sel.value === NEW_TOPIC) inp.focus(); };
  ok.onclick = async () => {
    const topic = sel.value === NEW_TOPIC ? inp.value.trim() : sel.value;
    if (!topic) { msg.className = "small err"; msg.textContent = "Write a name."; return; }
    try {
      const r = await api(`/api/my/problems/${p.id}/topic`, { method: "PATCH", body: JSON.stringify({ topic }) });
      p.topic = r.topic; MEM.fresh = p.id; MEM.freshTag = "🏷 moved to " + r.topic; paintMine(); paintTopics();
    } catch (e) { msg.className = "small err"; msg.textContent = e.message; }
  };
  row.append(sel, inp, ok, msg);
  return row;
}

async function loadSettings() {
  try {
    const s = await api("/api/settings");
    const cap = $("capPick"), hour = $("hourPick");
    if (!cap.options.length) {
      [3, 5, 8, 10, 15].forEach(n => cap.appendChild(new Option(n + " a day", n)));
      hour.appendChild(new Option("No reminder", ""));
      for (let h = 6; h <= 23; h++) hour.appendChild(new Option((h % 12 || 12) + (h < 12 ? " am" : " pm"), h));
    }
    cap.value = String(s.daily_cap); hour.value = s.remind_hour == null ? "" : String(s.remind_hour);
  } catch (e) { /* settings are optional */ }
}
async function saveSettings() {
  const msg = $("setMsg");
  try {
    await api("/api/settings", { method: "PUT", body: JSON.stringify({ daily_cap: +$("capPick").value, remind_hour: $("hourPick").value === "" ? null : +$("hourPick").value }) });
    msg.textContent = "Saved ✓"; setTimeout(() => { msg.textContent = ""; }, 1500); goMem();
  } catch (e) { msg.textContent = e.message; }
}

/* ---------- 👋 first-day checklist ---------- */
async function openOnboarding() {
  ["memToday", "memStats", "memMine"].forEach(id => $(id).classList.add("hidden"));
  $("memOnboard").classList.remove("hidden");
  if (!MEM.all) MEM.all = (await api("/api/problems")).problems;
  paintOnboarding();
}
function paintOnboarding() {
  const q = $("obSearch").value.trim().toLowerCase(), box = $("obList"); box.innerHTML = "";
  const by = {};
  MEM.all.filter(p => !q || (p.title + " " + p.topic + " " + p.pattern).toLowerCase().includes(q)).forEach(p => (by[p.topic] = by[p.topic] || []).push(p));
  Object.entries(by).forEach(([topic, ps]) => {
    const det = memEl("details", "topic obtopic"); det.open = !!q || Object.keys(by).length <= 3;
    const sum = memEl("summary"); const n = ps.filter(p => MEM.ticked.has(p.id)).length;
    sum.append(memEl("b", "", topic), memEl("span", "small " + (n ? "okt" : "muted"), n ? `${n} of ${ps.length} ✓` : `${ps.length}`));
    det.appendChild(sum);
    ps.forEach(p => {
      const lab = memEl("label", "obrow"); const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = MEM.ticked.has(p.id);
      cb.onchange = () => { cb.checked ? MEM.ticked.add(p.id) : MEM.ticked.delete(p.id); paintObCount(); const k = ps.filter(x => MEM.ticked.has(x.id)).length; sum.lastChild.className = "small " + (k ? "okt" : "muted"); sum.lastChild.textContent = k ? `${k} of ${ps.length} ✓` : `${ps.length}`; };
      lab.append(cb, memEl("span", "", p.title), diffBadge(p.difficulty)); det.appendChild(lab);
    });
    box.appendChild(det);
  });
  paintObCount();
}
function paintObCount() {
  const n = MEM.ticked.size;
  $("obCount").textContent = n ? `${n} ticked · back over the next 2 weeks` : "0 ticked";
  $("obSave").disabled = !n; $("obSave").textContent = n ? `Add ${n} problem${n > 1 ? "s" : ""}` : "Add them";
}
async function saveOnboarding() {
  const btn = $("obSave"); btn.disabled = true;
  try {
    const r = await api("/api/my/problems/bulk", { method: "POST", body: JSON.stringify({ problem_ids: [...MEM.ticked] }) });
    gotXP(btn, r); confetti(40); MEM.ticked.clear();
    $("obCount").textContent = `✓ ${r.added} added. Your first revision is tomorrow!`;
    setTimeout(() => goMem(), 1300);
  } catch (e) { btn.disabled = false; $("obCount").textContent = e.message; }
}

/* ---------- ✍️ revise one problem ---------- */
async function openRevise(id, mode) {
  clearInterval(MEM.timer);
  let c;
  try { c = await api("/api/my/problems/" + id); } catch (e) { return; }
  MEM.cur = c; setNav("revise"); show("revCard"); window.scrollTo({ top: 0 });
  $("revTitle").textContent = c.title; $("revDiff").textContent = c.difficulty; $("revDiff").className = "badge " + (c.difficulty || "").toLowerCase();
  $("revMeta").textContent = `${c.topic}${c.custom ? " · yours, not checked by us" : ""} · box ${c.box} of 4`;
  $("revSummary").textContent = c.summary || "Your own problem. Remember how you solved it?";
  $("revLink").href = c.link; $("revLink").classList.toggle("hidden", !c.link);
  $("revBox").textContent = c.reviews ? `revised ${c.reviews}×` : "first revision";
  $("revReport").classList.toggle("hidden", c.custom); $("reportForm").classList.add("hidden"); $("reportMsg").textContent = "";
  if (mode === "recall" && c.has_recall) startRecall(c); else startWrite(c);
}

function timerEl(seconds, onEnd) {
  const t = memEl("span", "revclock"); let left = seconds;
  const paint = () => { t.textContent = `⏱ ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`; t.classList.toggle("late", left <= 10); };
  paint(); clearInterval(MEM.timer);
  MEM.timer = setInterval(() => { left = Math.max(0, left - 1); paint(); if (!left) { clearInterval(MEM.timer); if (onEnd) onEnd(); } }, 1000);
  return t;
}

function startWrite(c) {
  const body = $("revBody"); body.innerHTML = "";
  const head = memEl("div", "row between");
  head.append(memEl("b", "", "Write your approach in 3–6 lines"), timerEl(180));
  const ta = document.createElement("textarea"); ta.rows = 5; ta.maxLength = 1500; ta.className = "revwrite";
  ta.placeholder = "From memory, e.g.\n- use a hash map of seen numbers\n- for each x, check target - x\n- O(n) time, O(n) space";
  const row = memEl("div", "row");
  const go = memEl("button", "primary", "🧠 Check my memory"), idk = memEl("button", "link", "I don't remember");
  row.append(go, idk);
  if (c.has_recall) { const q = memEl("button", "link", "⚡ Busy? 30-sec quiz instead"); q.onclick = () => startRecall(c); row.appendChild(q); }
  const out = memEl("div"); out.setAttribute("aria-live", "polite");
  body.append(head, ta, row, out);
  autoGrow(ta); ta.focus();
  const t0 = Date.now();
  const send = async (text) => {
    go.disabled = idk.disabled = true; out.innerHTML = '<div class="answer loading"><span class="dotty">Checking what you remembered</span></div>';
    try {
      const r = await api(`/api/revise/${c.id}`, { method: "POST", body: JSON.stringify({ text, time_sec: Math.round((Date.now() - t0) / 1000) }) });
      clearInterval(MEM.timer); ta.disabled = true; row.remove(); showResult(out, r, go);
    } catch (e) {
      go.disabled = idk.disabled = false;
      if (e.status === 503 || e.status === 502) { clearInterval(MEM.timer); row.remove(); ta.disabled = true; markYourself(out, c, e.message); }
      else { out.innerHTML = ""; out.appendChild(memEl("p", "err small", e.message)); }
    }
  };
  go.onclick = () => { if (ta.value.trim().length < 10) { out.innerHTML = ""; out.appendChild(memEl("p", "err small", "Write a little more: the idea, the data structure, the time.")); ta.focus(); return; } send(ta.value); };
  idk.onclick = () => send("");
  ta.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) go.click(); });
}

/* AI busy or not set up: show the key points and the student marks themselves (honest, still moves the schedule) */
async function markYourself(out, c, why) {
  out.innerHTML = "";
  try {
    const k = await api(`/api/revise/${c.id}/key-points`);
    const card = memEl("div", "teach");
    card.append(memEl("p", "small muted", "🤖 " + why), memEl("p", "label", "Compare with the key points:"));
    const ul = memEl("ul", "kplist"); k.key_points.forEach(p => ul.appendChild(memEl("li", "", p))); card.appendChild(ul);
    card.appendChild(memEl("p", "tq", "How much did you have?"));
    const row = memEl("div", "row");
    [["remembered", "✅ All of it"], ["partly", "🟡 Some of it"], ["forgot", "🔁 Not really"]].forEach(([res, label]) => {
      const b = memEl("button", res === "remembered" ? "primary" : "", label);
      b.onclick = async () => {
        row.querySelectorAll("button").forEach(x => x.disabled = true);
        try { const r = await api(`/api/revise/${c.id}/self`, { method: "POST", body: JSON.stringify({ result: res }) }); card.remove(); showResult(out, r, b, true); }
        catch (e) { row.querySelectorAll("button").forEach(x => x.disabled = false); card.appendChild(memEl("p", "err small", e.message)); }
      };
      row.appendChild(b);
    });
    card.appendChild(row); out.appendChild(card);
  } catch (e) { out.appendChild(memEl("p", "err small", e.message)); }
}

const MEM_VERDICT = { remembered: ["✅ You remembered it!", "ok"], partly: ["🟡 You remembered part of it", "mid"], forgot: ["🔁 Not yet. That's okay!", "no"] };
function showResult(out, r, btn, self) {
  out.innerHTML = "";
  const [title, cls] = MEM_VERDICT[r.result], card = memEl("div", "teach");
  card.appendChild(memEl("div", "tverdict " + cls, title));
  if (!self && r.key_points) {
    const ul = memEl("ul", "kpmarks");
    r.key_points.forEach(k => ul.appendChild(memEl("li", k.hit ? "hit" : "miss", (k.hit ? "✓ " : "✗ ") + k.text)));
    card.append(memEl("p", "label", `Key points: ${r.hit.length} of ${r.total} remembered`), ul);
    if (r.tip) card.appendChild(memEl("p", "tq", "💡 " + r.tip));
    if (r.different_but_correct) card.appendChild(memEl("p", "small okt", "Your way is different, and it works too. 👍"));
  }
  card.appendChild(boxMove(r));
  if (r.result !== "remembered" && !self && r.key_points.some(k => !k.hit)) card.appendChild(memEl("p", "small", "📒 The missed points are saved in your Notebook."));
  if (r.tip_made) card.appendChild(memEl("p", "small", "💡 You missed the same thing 3 times. We made a tip for you on Home."));
  if (r.result === "forgot") {
    const learn = memEl("button", "", "🧩 Learn it again, step by step");
    learn.onclick = () => { goDsa(); $("problem").value = `${r.title}: ${r.summary || ""}`.trim(); makeSteps(); };
    card.appendChild(learn);
  }
  if (MEM.cur) card.appendChild(doubtBox(MEM.cur));
  const nextRow = memEl("div", "row"); nextRow.style.marginTop = "12px";
  const next = memEl("button", "primary", "Next ➜"); next.onclick = nextDue; nextRow.appendChild(next);
  card.appendChild(nextRow);
  out.appendChild(card);
  gotXP(btn, r);
  if (r.result === "remembered") confetti(30);
  next.focus({ preventScroll: true });
}

/* Doubt helper (RAG): only AFTER the student has tried to recall, so it never spoils the thinking.
   The server finds the closest checked notes and the AI answers only from them. */
function doubtBox(c) {
  const box = memEl("div", "doubt");
  const open = memEl("button", "link", "🤔 Still have a doubt? Ask about this problem");
  box.appendChild(open);
  open.onclick = () => {
    open.remove();
    const row = memEl("div", "doubtrow");
    const inp = document.createElement("input"); inp.maxLength = 300;
    inp.placeholder = `e.g. Why can't I use two pointers in ${c.title}?`;
    const go = memEl("button", "", "Ask");
    row.append(inp, go);
    const out = memEl("div"); out.setAttribute("aria-live", "polite");
    box.append(row, out); inp.focus();
    const send = async () => {
      const doubt = inp.value.trim();
      if (doubt.length < 5) { out.innerHTML = ""; out.appendChild(memEl("p", "err small", "Write your doubt in a few words.")); inp.focus(); return; }
      go.disabled = true; out.innerHTML = '<div class="answer loading"><span class="dotty">Looking in our notes</span></div>';
      try {
        const r = await api(`/api/revise/${c.id}/ask`, { method: "POST", body: JSON.stringify({ doubt }) });
        out.innerHTML = "";
        const a = memEl("div", "answer" + (r.found ? "" : " nf"));
        a.appendChild(memEl("p", "atext", (r.found ? "💬 " : "🤷 ") + r.answer));
        if (r.found && r.sources.length) a.appendChild(memEl("p", "small muted src", "📎 From: " + r.sources.map(x => x.title).join(", ")));
        a.appendChild(memEl("p", "small muted", `${r.doubts_left} AI questions left today`));
        out.appendChild(a);
        gotXP(go, r);
        inp.value = ""; inp.placeholder = "Another doubt?";
      } catch (e) { out.innerHTML = ""; out.appendChild(memEl("p", "err small", e.message)); }
      go.disabled = false;
    };
    go.onclick = send;
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); send(); } });
  };
  return box;
}

function boxMove(r) {
  const d = memEl("div", "boxmove");
  for (let b = 0; b < GAPS.length; b++) { const s = memEl("span", "bx" + (b === r.box_after ? " on" : "") + (b === r.box_before && b !== r.box_after ? " was" : ""), String(b)); d.appendChild(s); }
  const word = r.box_after > r.box_before ? "📦 Moved up!" : r.box_after < r.box_before ? "📦 Back to box 0." : "📦 Same box.";
  d.appendChild(memEl("span", "small", ` ${word} Back in ${r.days} day${r.days > 1 ? "s" : ""}.`));
  return d;
}

async function nextDue() {
  try {
    const t = await api("/api/today");
    if (t.due.length) { openRevise(t.due[0].id, "write"); return; }
  } catch (e) { /* fall through to the page */ }
  location.hash = "#dsa"; goMem();
}

/* ⚡ 30-second recall: pick the pattern, then the time */
async function startRecall(c) {
  const body = $("revBody"); body.innerHTML = "";
  let q; try { q = await api(`/api/recall/${c.id}`); } catch (e) { startWrite(c); return; }
  const pick = { pattern: null, complexity: null }, clock = memEl("span");
  const head = memEl("div", "row between"); head.append(memEl("b", "", "⚡ 30-second recall"), clock);
  let sent = false;
  const step = memEl("div");
  body.append(head, step);
  const ask = (label, opts, key, then) => {
    step.innerHTML = ""; step.appendChild(memEl("p", "qprompt", label));
    const box = memEl("div", "opts");
    opts.forEach(o => { const b = memEl("button", "opt", o); b.onclick = () => { pick[key] = o; then(); }; box.appendChild(b); });
    step.appendChild(box);
  };
  const submit = async () => {
    if (sent) return; sent = true;
    clearInterval(MEM.timer); step.innerHTML = '<div class="answer loading"><span class="dotty">Checking</span></div>';
    try {
      const r = await api(`/api/recall/${c.id}`, { method: "POST", body: JSON.stringify({ pattern: pick.pattern || "", complexity: pick.complexity || "" }) });
      step.innerHTML = "";
      const lines = memEl("ul", "kpmarks");
      lines.append(memEl("li", r.pattern_ok ? "hit" : "miss", (r.pattern_ok ? "✓ " : "✗ ") + "Pattern: " + r.pattern), memEl("li", r.complexity_ok ? "hit" : "miss", (r.complexity_ok ? "✓ " : "✗ ") + "Time: " + r.complexity));
      const wrap = memEl("div"); step.appendChild(wrap);
      showResult(wrap, { ...r, key_points: null, hit: [], total: 0 }, head, true);
      wrap.firstChild.insertBefore(lines, wrap.firstChild.children[1]);
      const kp = memEl("details", "small"); kp.appendChild(memEl("summary", "", "See all key points"));
      const ul = memEl("ul", "kplist"); (r.key_points || []).forEach(p => ul.appendChild(memEl("li", "", p))); kp.appendChild(ul);
      wrap.firstChild.insertBefore(kp, wrap.firstChild.children[2]);
    } catch (e) { step.innerHTML = ""; step.appendChild(memEl("p", "err small", e.message)); }
  };
  ask(`Which pattern solves ${q.title}?`, q.pattern_options, "pattern", () => ask("And the best time?", q.complexity_options, "complexity", submit));
  head.replaceChild(timerEl(30, submit), clock);
}

async function sendReport(e) {
  e.preventDefault();
  const msg = $("reportMsg"), text = $("reportIn").value.trim();
  if (text.length < 5) { msg.className = "small err"; msg.textContent = "Tell us what looks wrong."; return; }
  try {
    const r = await api(`/api/report/${MEM.cur.problem_id}`, { method: "POST", body: JSON.stringify({ body: text }) });
    msg.className = "small okt"; msg.textContent = "✓ " + r.message; $("reportIn").value = "";
  } catch (err) { msg.className = "small err"; msg.textContent = err.message; }
}

document.addEventListener("DOMContentLoaded", () => {
  let t = null;
  $("probSearch").oninput = () => { clearTimeout(t); t = setTimeout(() => { MEM.search = $("probSearch").value.trim(); paintProblems(); }, 150); };
  $("tabRev").onclick = () => { location.hash = "#dsa"; };
  $("tabBank").onclick = () => { location.hash = "#guided"; };
  $("cTopic").onchange = () => { const isNew = $("cTopic").value === NEW_TOPIC; $("cTopicNew").classList.toggle("hidden", !isNew); if (isNew) $("cTopicNew").focus(); };
  $("cPattern").onchange = () => { const isNew = $("cPattern").value === NEW_PATTERN; $("cPatternNew").classList.toggle("hidden", !isNew); if (isNew) $("cPatternNew").focus(); };
  const fillTitle = () => { if (!$("cTitle").value.trim()) $("cTitle").value = titleFromLink($("cLink").value.trim()); };
  $("cLink").addEventListener("change", fillTitle); $("cLink").addEventListener("paste", () => setTimeout(fillTitle, 0));
  $("obSearch").oninput = paintOnboarding;
  $("obSave").onclick = saveOnboarding;
  $("obSkip").onclick = () => { $("memOnboard").classList.add("hidden"); $("probSearch").focus(); };
  $("memSignup").onclick = () => openAuth("signup", "dsa");
  $("memLogin").onclick = () => openAuth("login", "dsa");
  $("customForm").onsubmit = saveCustom; paintCustomRate();
  paintTopicPicker(); paintPatternPicker();
  $("mineFilter").onchange = () => { MEM.filter = $("mineFilter").value; paintMine(); };
  document.querySelectorAll("[data-mem]").forEach(b => b.onclick = () => { $("mineFilter").value = b.dataset.mem; MEM.filter = b.dataset.mem; paintMine(); $("memMine").scrollIntoView({ behavior: "smooth" }); });
  $("capPick").onchange = saveSettings; $("hourPick").onchange = saveSettings;
  $("revBack").onclick = () => { clearInterval(MEM.timer); location.hash = "#dsa"; goMem(); };
  $("revReport").onclick = () => { $("reportForm").classList.toggle("hidden"); $("reportIn").focus(); };
  $("reportForm").onsubmit = sendReport;
});
