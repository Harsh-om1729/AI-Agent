/* DSA Progress card on the Sheet tracker: a ring by difficulty, a topics slide and a this-week slide.
   Everything is tappable: a difficulty filters the list, a topic opens it, "Next" jumps to the next problem.
   Uses SHEET, paintSheet, savePrefs from sheets.js and $, openQuestion from the other files. */

const TRK = { slide: 0, drawn: false };
const TRK_SLIDES = ["By level", "By topic", "This week"];
const LEVELS = [["Easy", "var(--ok)"], ["Medium", "var(--gold)"], ["Hard", "var(--no)"], ["", "var(--muted)"]];
const SVGNS = "http://www.w3.org/2000/svg";

function trkEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function allItems(d) { return d.topics.flatMap(t => t.items); }

function paintTracker(d) {
  const body = $("trkBody"); body.innerHTML = "";
  $("trkTitle").textContent = "DSA Progress · " + TRK_SLIDES[TRK.slide];
  if (TRK.slide === 0) body.appendChild(ringSlide(d));
  else if (TRK.slide === 1) body.appendChild(topicSlide(d));
  else body.appendChild(weekSlide(d));
  const dots = $("trkDots"); dots.innerHTML = "";
  TRK_SLIDES.forEach((name, n) => {
    const b = trkEl("button", "trkdot"); b.setAttribute("aria-label", name); b.setAttribute("aria-pressed", n === TRK.slide);
    b.onclick = () => { TRK.slide = n; TRK.drawn = false; paintTracker(SHEET.data); };
    dots.appendChild(b);
  });
  paintNext(d);
  TRK.drawn = true;
}

/* ---- slide 1: the ring. Each level gets a piece of the circle as big as its share of problems. ---- */
function ringSlide(d) {
  const items = allItems(d), wrap = trkEl("div", "trkring");
  const groups = LEVELS.map(([name, color]) => {
    const mine = items.filter(i => (i.difficulty || "") === name);
    return { name, color, total: mine.length, done: mine.filter(i => i.status === "done").length };
  }).filter(g => g.total);
  const R = 52, C = 2 * Math.PI * R, gap = groups.length > 1 ? 16 : 0, room = C - gap * groups.length;
  const svg = document.createElementNS(SVGNS, "svg"); svg.setAttribute("viewBox", "0 0 128 128"); svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `${d.done} of ${d.total} problems done`);
  const arc = (color, len, start, faded) => {
    const c = document.createElementNS(SVGNS, "circle");
    c.setAttribute("cx", 64); c.setAttribute("cy", 64); c.setAttribute("r", R); c.setAttribute("fill", "none");
    c.setAttribute("stroke", color); c.setAttribute("stroke-width", 9); c.setAttribute("stroke-linecap", "round");
    c.setAttribute("stroke-dasharray", `${len} ${C}`); c.setAttribute("stroke-dashoffset", -start);
    if (faded) c.setAttribute("opacity", ".22");
    svg.appendChild(c); return c;
  };
  let at = gap / 2;
  groups.forEach(g => {
    const len = d.total ? room * g.total / d.total : 0;
    arc(g.color, len, at, true);
    if (g.done) {
      const want = Math.max(len * g.done / g.total, 0.01), p = arc(g.color, TRK.drawn ? want : 0.01, at, false);
      p.style.transition = "stroke-dasharray .9s cubic-bezier(.22,1,.36,1)";
      requestAnimationFrame(() => requestAnimationFrame(() => p.setAttribute("stroke-dasharray", `${want} ${C}`)));
    }
    at += len + gap;
  });
  if (!groups.length) arc("var(--line)", C, 0, false);
  const mid = trkEl("div", "trkmid");
  mid.append(trkEl("b", "", String(d.done)), trkEl("span", "muted small", "/ " + d.total));
  const ringBox = trkEl("div", "trksvg"); ringBox.append(svg, mid);

  const legend = trkEl("div", "trklegend");
  groups.forEach(g => {
    const row = trkEl(g.name ? "button" : "div", "trklvl");
    const dot = trkEl("i"); dot.style.background = g.color;
    const txt = trkEl("span"); txt.append(trkEl("span", "muted", g.name || "Level not set"), trkEl("b", "", String(g.done)), trkEl("span", "muted small", " / " + g.total));
    row.append(dot, txt);
    if (g.name) {
      row.setAttribute("aria-pressed", SHEET.diff === g.name);
      row.setAttribute("aria-label", `${g.name}: ${g.done} of ${g.total} done. Tap to show only ${g.name}.`);
      row.onclick = () => { SHEET.diff = SHEET.diff === g.name ? "" : g.name; $("sheetDiff").value = SHEET.diff; savePrefs(); paintSheet(); };
    }
    legend.appendChild(row);
  });
  if (!groups.length) legend.appendChild(trkEl("p", "muted small", "No problems here yet."));
  else legend.appendChild(trkEl("p", "muted small trktip", SHEET.diff ? `Showing ${SHEET.diff} only. Tap again to clear.` : "Tap a level to filter the list."));
  wrap.append(ringBox, legend);
  return wrap;
}

/* ---- slide 2: topics. The one with the most left to do gets a "focus here" tag. ---- */
function topicSlide(d) {
  const wrap = trkEl("div", "trktopics");
  const open = d.topics.filter(t => t.total && t.done < t.total);
  const weak = open.length > 1 ? open.reduce((a, b) => (b.done / b.total < a.done / a.total ? b : a)) : null;
  d.topics.forEach(t => {
    const b = trkEl("button", "trktopic");
    const top = trkEl("span", "trktop"); top.append(trkEl("b", "", t.name));
    if (t === weak && d.done) top.append(trkEl("span", "trktag", "focus here"));
    if (t.total && t.done === t.total) top.append(trkEl("span", "trktag ok", "✓ done"));
    top.append(trkEl("span", "muted small", `${t.done}/${t.total}`));
    const bar = trkEl("div", "pbar"), fill = trkEl("i"); bar.appendChild(fill);
    requestAnimationFrame(() => { fill.style.width = (t.total ? t.done / t.total * 100 : 0) + "%"; });
    b.append(top, bar);
    b.onclick = () => jumpTo(t.name, null);
    wrap.appendChild(b);
  });
  if (!d.topics.length) wrap.appendChild(trkEl("p", "muted small", "No topics yet."));
  return wrap;
}

/* ---- slide 3: the last 7 days ---- */
function weekSlide(d) {
  const wrap = trkEl("div", "trkweek"), week = d.week || [];
  const sum = week.reduce((a, x) => a + x.done, 0), max = Math.max(1, ...week.map(x => x.done));
  let run = 0; for (let n = week.length - 1; n >= 0 && week[n].done; n--) run++;
  const head = trkEl("div", "row between");
  head.append(trkEl("b", "", sum ? `${sum} done in the last 7 days` : "Nothing ticked this week yet"),
              trkEl("span", "muted small", run > 1 ? `🔥 ${run} days in a row` : ""));
  const bars = trkEl("div", "trkbars");
  week.forEach((x, n) => {
    const col = trkEl("div", "trkcol" + (n === week.length - 1 ? " today" : ""));
    const bar = trkEl("i"); bar.style.height = "0%";
    requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.height = (x.done / max * 100) + "%"; }));
    const day = new Date(x.day + "T00:00:00").toLocaleDateString("en-IN", { weekday: "short" }).slice(0, 2);
    col.append(trkEl("span", "small", x.done ? String(x.done) : ""), bar, trkEl("span", "muted small", n === week.length - 1 ? "Today" : day));
    col.title = `${x.day}: ${x.done} done`;
    bars.appendChild(col);
  });
  wrap.append(head, bars);
  if (d.revise) {
    const r = trkEl("button", "trkrev", `🔁 ${d.revise} waiting to revise → show them`);
    r.onclick = () => {
      SHEET.st = "revise"; savePrefs();
      document.querySelectorAll(".fchip").forEach(x => x.setAttribute("aria-pressed", x.dataset.st === "revise"));
      paintSheet(); $("sheetList").scrollIntoView({ behavior: "smooth", block: "start" });
    };
    wrap.appendChild(r);
  }
  return wrap;
}

/* ---- always visible: one button to the next problem that is not done ---- */
function paintNext(d) {
  const box = $("trkNext"); box.innerHTML = "";
  if (!d.total) return;
  const next = allItems(d).find(i => i.status === "todo") || allItems(d).find(i => i.status === "revise");
  if (!next) { box.appendChild(trkEl("div", "done-banner", "🏆 Every problem in this sheet is done!")); return; }
  const b = trkEl("button", "primary trknext");
  b.append(trkEl("span", "", (next.status === "revise" ? "🔁 Revise: " : "▶ Next: ") + next.title),
           trkEl("span", "small", [next.topic, next.difficulty].filter(Boolean).join(" · ")));
  b.onclick = () => { if (next.question_id) openQuestion(next.question_id, b); else jumpTo(next.topic, next.key); };
  box.appendChild(b);
}

/* Open a topic in the list below (and flash one row), clearing filters that would hide it. */
function jumpTo(topicName, key) {
  SHEET.st = "all"; SHEET.diff = ""; SHEET.q = ""; $("sheetDiff").value = ""; if ($("sheetSearch")) $("sheetSearch").value = "";
  document.querySelectorAll(".fchip").forEach(x => x.setAttribute("aria-pressed", x.dataset.st === "all"));
  SHEET.open.add(topicName); savePrefs(); paintSheet();
  const row = key && document.querySelector(`#sheetList li[data-key="${CSS.escape(key)}"]`);
  const det = [...document.querySelectorAll("#sheetList details.topic")].find(x => x.querySelector("summary b").textContent === topicName);
  const target = row || det;
  if (target) { target.scrollIntoView({ behavior: "smooth", block: row ? "center" : "start" }); if (row) { row.classList.add("flash"); setTimeout(() => row.classList.remove("flash"), 1600); } }
}

/* Swipe left / right on the card to change the slide (phones). */
document.addEventListener("DOMContentLoaded", () => {
  const card = $("tracker"); let x0 = null;
  card.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
  card.addEventListener("touchend", e => {
    if (x0 == null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) < 50 || !SHEET.data) return;
    TRK.slide = (TRK.slide + (dx < 0 ? 1 : TRK_SLIDES.length - 1)) % TRK_SLIDES.length; TRK.drawn = false; paintTracker(SHEET.data);
  }, { passive: true });
});
