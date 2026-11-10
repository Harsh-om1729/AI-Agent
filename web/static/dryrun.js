/* 🔍 Dry run: the screen does the paper dry run for you, on YOUR OWN code.
   Every line is one step. You see the current line, each variable (lists as boxes, grids as rows),
   the calls a recursive function makes (as a tree) and what was printed so far.
   The code runs in your browser (dryrun-worker.js), not on our server. Python only for now.
   Uses $, getCode from app.js. */

const DRY = { worker: null, ready: false, data: null, at: 0, lines: [], timer: null, code: "" };
const DRY_MAX_STEPS = 800, DRY_TIMEOUT_MS = 8000;
// names students use for positions in a list: we draw them as a small ↑ under the box
const POINTER_NAMES = new Set(["i", "j", "k", "l", "r", "lo", "hi", "low", "high", "mid", "left", "right", "start", "end", "idx", "index",
  "pos", "p", "q", "fast", "slow", "cur", "curr", "top", "front", "rear", "a", "b"]);

function dEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

/* ---------- running ---------- */
function dryMessage(text, isErr) {
  $("dryOut").classList.add("hidden");
  const out = $("runOut"); out.innerHTML = "";
  out.appendChild(dEl("p", isErr ? "err" : "muted small", text));
}

function startDryRun() {
  if ($("lang").value !== "python") { dryMessage("Dry run works with Python for now. Switch the language to Python.", true); return; }
  const code = getCode();
  if (!code.trim()) { dryMessage("Write some code first, then press Dry run.", true); return; }
  const btn = $("dryBtn"); btn.disabled = true;
  DRY.code = code;      // the code of THIS run (the worker's reply handler is made only once)
  dryMessage(DRY.ready ? "Running your code step by step…" : "Getting Python ready (first time takes about 10 seconds)…");
  if (!DRY.worker) {
    DRY.worker = new Worker("/static/dryrun-worker.js");
    DRY.worker.onerror = () => dryFail("Could not load Python. Check your internet and try again.");
    DRY.worker.onmessage = (e) => {
      if (e.data.type === "ready") { DRY.ready = true; armTimeout(); dryMessage("Running your code step by step…"); }
      else if (e.data.type === "fail") dryFail("Dry run could not start: " + e.data.message);
      else if (e.data.type === "done") { clearTimeout(DRY.timer); btn.disabled = false; showDryRun(JSON.parse(e.data.json), DRY.code); }
    };
  } else armTimeout();
  DRY.worker.postMessage({ code, stdin: $("stdin").value, maxSteps: DRY_MAX_STEPS });
}
function armTimeout() {      // a loop that never ends would hang forever: stop it
  clearTimeout(DRY.timer);
  DRY.timer = setTimeout(() => dryFail("Your code ran for too long and was stopped. Is there a loop that never ends? Try a smaller input."), DRY_TIMEOUT_MS);
}
function dryFail(text) {
  clearTimeout(DRY.timer);
  if (DRY.worker) { DRY.worker.terminate(); DRY.worker = null; DRY.ready = false; }
  $("dryBtn").disabled = false; dryMessage(text, true);
}

/* ---------- showing ---------- */
function showDryRun(data, code) {
  DRY.data = data; DRY.at = 0; DRY.lines = code.split("\n");
  $("runOut").innerHTML = "";
  if (!data.steps.length) {      // usually a syntax error: nothing ran
    const e = data.error;
    dryMessage(e ? `${e.type} on line ${e.line}: ${e.msg}. Fix it, then press Dry run again.` : "Nothing ran. Is the code empty?", true);
    return;
  }
  const box = $("dryCode"); box.innerHTML = "";
  DRY.lines.forEach((text, n) => { const row = dEl("div"); row.append(dEl("span", "", String(n + 1)), dEl("span", "", text || " ")); box.appendChild(row); });
  $("drySlider").max = data.steps.length - 1;
  $("dryOut").classList.remove("hidden");
  paintDry();
  $("dryOut").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function callOf(id) { return id ? DRY.data.calls[id - 1] : null; }
function plain(v) {      // a value as short text
  if (!v) return "";
  if (v.t === "val") return v.v === null ? "None" : v.v === true ? "True" : v.v === false ? "False" : String(v.v);
  if (v.t === "num" || v.t === "obj") return String(v.v);
  if (v.t === "str") return JSON.stringify(v.v) + (v.more ? "…" : "");
  if (v.t === "dict") return "{" + v.v.map(([k, x]) => plain(k) + ": " + plain(x)).join(", ") + (v.n > v.v.length ? ", …" : "") + "}";
  const open = v.t === "tuple" ? "(" : v.t === "set" ? "{" : "[", close = v.t === "tuple" ? ")" : v.t === "set" ? "}" : "]";
  return open + v.v.map(plain).join(", ") + (v.n > v.v.length ? ", …" : "") + close;
}
const isSimple = v => v.t === "val" || v.t === "num" || v.t === "str";
const isRow = v => (v.t === "list" || v.t === "tuple") && v.v.every(isSimple);
const isGrid = v => v.t === "list" && v.v.length > 0 && v.v.length <= 12 && v.v.every(r => r.t === "list" && r.v.length <= 12 && r.v.every(isSimple));

/* One list as a row of boxes: value inside, index below, pointer names under the box they point at. */
function drawRow(v, old, pointers, withIndex) {
  const row = dEl("div", "vrow");
  if (!v.v.length) row.appendChild(dEl("span", "muted small", v.t === "tuple" ? "( ) empty" : "[ ] empty"));
  v.v.forEach((cell, n) => {
    const col = dEl("div", "vcol"), changed = old && (!old.v || plain(old.v[n]) !== plain(cell));
    col.appendChild(dEl("div", "vbox" + (changed ? " yellow" : ""), plain(cell)));
    if (withIndex) col.appendChild(dEl("div", "vidx", String(n)));
    const names = (pointers || []).filter(([, at]) => at === n).map(([name]) => name);
    if (names.length) col.appendChild(dEl("div", "vptr", "↑\n" + names.join(",")));
    row.appendChild(col);
  });
  if (v.n > v.v.length) row.appendChild(dEl("span", "muted small", `… ${v.n - v.v.length} more`));
  return row;
}

function drawValue(v, old, pointers) {
  const wrap = dEl("div");
  const changedAll = old !== undefined && (old === null || plain(old) !== plain(v));
  if (isGrid(v)) v.v.forEach((r, n) => wrap.appendChild(drawRow(r, old === undefined ? null : (old && old.v && old.v[n]) || {}, null, false)));
  else if (isRow(v)) wrap.appendChild(drawRow(v, old === undefined ? null : (old || {}), v.t === "list" ? pointers : null, true));
  else if (v.t === "dict" || v.t === "set") {
    const kv = dEl("div", "drykv");
    if (!v.v.length) kv.appendChild(dEl("span", "muted small", "empty"));
    const before = new Set(old && old.v ? old.v.map(x => plain(v.t === "dict" ? x[0] : x) + "=" + (v.t === "dict" ? plain(x[1]) : "")) : []);
    v.v.forEach(x => {
      const key = v.t === "dict" ? plain(x[0]) : plain(x), val = v.t === "dict" ? plain(x[1]) : "";
      kv.appendChild(dEl("div", "vbox" + (old !== undefined && !before.has(key + "=" + val) ? " yellow" : ""), v.t === "dict" ? `${key} → ${val}` : key));
    });
    wrap.appendChild(kv);
  } else wrap.appendChild(dEl("div", "vbox one" + (changedAll ? " yellow" : ""), plain(v)));
  return wrap;
}

function drawVars(title, now, before) {
  const names = Object.keys(now);
  if (!names.length) return null;
  const group = dEl("div", "drygroup"); group.appendChild(dEl("p", "label", title));
  const ints = names.filter(n => now[n].t === "val" && Number.isInteger(now[n].v) && POINTER_NAMES.has(n)).map(n => [n, now[n].v]);
  names.forEach(name => {
    const line = dEl("div", "dryvar"); line.appendChild(dEl("b", "", name)); line.lastChild.title = name;
    const old = before ? (name in before ? before[name] : null) : undefined;      // undefined = nothing to compare with
    line.appendChild(drawValue(now[name], old, ints));
    group.appendChild(line);
  });
  return group;
}

function paintDry() {
  const d = DRY.data, s = d.steps[DRY.at], total = d.steps.length, call = callOf(s.c);
  $("dryCount").textContent = `Step ${DRY.at + 1} of ${total}`;
  $("drySlider").value = DRY.at;
  $("dryPrev").disabled = DRY.at === 0; $("dryNext").disabled = DRY.at === total - 1;

  // the code, with the current line marked
  const rows = $("dryCode").children;
  for (let n = 0; n < rows.length; n++) rows[n].className = n === s.l - 1 ? "now" + (s.e === "error" ? " err" : "") : "";
  const cur = rows[s.l - 1], box = $("dryCode");
  if (cur) box.scrollTop = Math.max(0, cur.offsetTop - box.clientHeight / 2);

  // the previous step of the SAME call tells us what just changed
  let prev = null;
  for (let n = DRY.at - 1; n >= 0; n--) if (d.steps[n].c === s.c) { prev = d.steps[n]; break; }
  const changed = prev ? Object.keys(s.v).filter(k => !(k in prev.v) || plain(prev.v[k]) !== plain(s.v[k])) : [];

  // one short sentence
  const say = $("drySay"); say.className = "drysay" + (s.e === "error" ? " err" : "");
  const tell = k => { const t = plain(s.v[k]); return `${k} = ${t.length > 28 ? t.slice(0, 27) + "…" : t}`; };
  if (s.e === "error") say.textContent = `💥 Line ${s.l} crashed. ${d.error.type}: ${d.error.msg}`;
  else if (s.e === "call") say.textContent = `📞 ${call.n}(${call.a}) is called. A new copy of the function starts.`;
  else if (s.e === "return") say.textContent = `↩ ${call.n}(${call.a}) is done. It gives back ${plain(s.r)}` + (call.p ? ` to ${callOf(call.p).n}(${callOf(call.p).a}).` : ".");
  else say.textContent = `▶ Line ${s.l} runs next.` + (changed.length ? ` Just changed: ${changed.slice(0, 3).map(tell).join(", ")}.` : "");
  if (DRY.at === total - 1 && s.e !== "error") say.textContent += d.cut ? ` ✋ Stopped after ${total} steps. Use a smaller input to see the rest.` : " ✅ That was the last step.";

  // variables
  const vars = $("dryVars"); vars.innerHTML = "";
  const mine = drawVars(call ? `Inside ${call.n}(${call.a})` : "Variables", s.v, prev ? prev.v : null);
  if (mine) vars.appendChild(mine); else vars.appendChild(dEl("p", "muted small", "No variables yet."));
  const outer = call ? drawVars("Outside the function", s.g, prev ? prev.g : null) : null;
  if (outer) vars.appendChild(outer);

  // the calls so far, as a tree: yellow = running now, plain = waiting for an answer, green = finished
  const calls = $("dryCalls"); calls.innerHTML = "";
  const seen = d.calls.filter(c => c.s <= DRY.at);
  if (seen.length) {
    const group = dEl("div", "drygroup"); group.appendChild(dEl("p", "label", `Calls so far (${seen.length}). Deeper call = more to the right.`));
    const list = dEl("div", "drycalls"); let nowRow = null;
    seen.forEach(c => {
      const done = c.e <= DRY.at && !(c.e === DRY.at && s.e !== "return") && !c.open, isNow = c.id === s.c;
      const row = dEl("div", "drycall" + (isNow ? " now" : done ? " done" : " on"), `${c.n}(${c.a})` + (done || (isNow && s.e === "return") ? `  → ${c.r}` : isNow ? "  ← here" : "  … waiting"));
      row.style.marginLeft = Math.min(c.d - 1, 12) * 14 + "px";
      row.onclick = () => { DRY.at = c.s; paintDry(); };
      row.title = "Tap to jump to this call";
      if (isNow) nowRow = row;
      list.appendChild(row);
    });
    group.appendChild(list); calls.appendChild(group);
    if (nowRow) list.scrollTop = Math.max(0, nowRow.offsetTop - list.offsetTop - list.clientHeight / 2);
  }

  // printed so far (a "line" step is BEFORE the line runs, so use the next step's count on the last step)
  const printed = $("dryPrint"); printed.innerHTML = "";
  const upto = DRY.at === total - 1 ? d.out.length : s.o;
  if (upto > 0) { printed.appendChild(dEl("p", "label", "Printed so far")); printed.appendChild(dEl("pre", "dryprint", d.out.slice(0, upto))); }
}

function dryStep(by) {
  if (!DRY.data) return;
  DRY.at = Math.max(0, Math.min(DRY.data.steps.length - 1, DRY.at + by)); paintDry();
}

document.addEventListener("DOMContentLoaded", () => {
  $("dryBtn").onclick = startDryRun;
  $("dryNext").onclick = () => dryStep(1);
  $("dryPrev").onclick = () => dryStep(-1);
  $("dryFirst").onclick = () => { DRY.at = 0; paintDry(); };
  $("drySlider").oninput = () => { DRY.at = Number($("drySlider").value); paintDry(); };
  $("dryClose").onclick = () => { $("dryOut").classList.add("hidden"); DRY.data = null; };
  document.addEventListener("keydown", e => {      // arrow keys step when you are not typing
    if (!DRY.data || $("dryOut").classList.contains("hidden")) return;
    if (e.target.closest && e.target.closest("input, textarea, select, .CodeMirror")) return;
    if (e.key === "ArrowRight") { dryStep(1); e.preventDefault(); } else if (e.key === "ArrowLeft") { dryStep(-1); e.preventDefault(); }
  });
});
