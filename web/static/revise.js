/* 🧠 Revise mode (pseudo_check): on a question you solved before, write your approach from memory FIRST.
   We mark each key point remembered / missed, then the steps are there to refresh what you missed.
   Missed points go to your mistake index; the same miss 3 times = a tip on Home.
   Uses $, api, me, data, floatXP, paintTop, levelUp, confetti from app.js. */

const REVISE = { start: 0, qid: null };
const RESULT_TEXT = { remembered: ["✅ You remembered it!", "ok"], partly: ["🟡 You remembered part of it", "mid"], forgot: ["🔁 Not yet. That's okay!", "no"] };

function rEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

/* Called by start() for every problem. */
function startRevise(d) {
  const show = !!(me && d.question_id && ["solved", "accepted"].includes(d.status) && (d.key_points || []).length);
  REVISE.qid = show ? d.question_id : null; REVISE.start = Date.now();
  $("reviseBox").classList.toggle("hidden", !show);
  $("stepArea").classList.toggle("hidden", show);          // recall first, then the steps
  $("reviseIn").value = ""; $("reviseOut").innerHTML = ""; $("reviseBtn").disabled = false;
  $("reviseBtn").classList.remove("hidden"); $("reviseIn").classList.remove("hidden");
}

function endRevise() {
  $("stepArea").classList.remove("hidden");
  $("reviseBtn").classList.add("hidden"); $("reviseSkip").textContent = "Hide this";
}

async function checkMemory() {
  const text = $("reviseIn").value.trim(), out = $("reviseOut"), btn = $("reviseBtn");
  if (text.length < 10 && !out.dataset.warned) {
    out.dataset.warned = "1";
    out.innerHTML = '<p class="err small">Write a little more: what is the trick, and which data structure? (Press again to check anyway.)</p>';
    return;
  }
  delete out.dataset.warned;
  btn.disabled = true; out.innerHTML = '<div class="answer loading"><span class="dotty">Checking what you remembered</span></div>';
  try {
    const r = await api(`/api/dsa/revise/${REVISE.qid}`, { method: "POST", body: JSON.stringify({
      text, hints_used: 0, time_sec: Math.round((Date.now() - REVISE.start) / 1000) }) });
    out.innerHTML = "";
    const [title, cls] = RESULT_TEXT[r.result];
    const card = rEl("div", "teach");
    card.appendChild(rEl("div", "tverdict " + cls, title));
    const ul = rEl("ul", "kpmarks");
    r.key_points.forEach(k => { const li = rEl("li", k.hit ? "hit" : "miss", (k.hit ? "✓ " : "✗ ") + k.text); ul.appendChild(li); });
    card.append(rEl("p", "label", `Key points: ${r.hit.length} of ${r.key_points.length} remembered`), ul, rEl("p", "tq", "💡 " + r.tip));
    if (r.different_but_correct) card.appendChild(rEl("p", "small okt", "Your way is different, and it works too. 👍"));
    if (r.revisit) card.appendChild(rEl("div", "match ok", r.revisit.mastered ? "🏆 All 3 revisits done. Mastered!" : `📅 Revisit ${r.revisit.stage} of 3 done ✓`));
    if (r.result === "forgot") card.appendChild(rEl("p", "small", "It comes back tomorrow. Do the steps now to refresh it."));
    if (r.tip_made) card.appendChild(rEl("p", "small", "💡 We made a tip for you on the Home page."));
    out.appendChild(card);
    $("reviseIn").classList.add("hidden");
    if (r.xp_earned) { floatXP(btn, r.xp_earned); me.progress = r.progress; paintTop(); if (r.leveled_up) setTimeout(() => levelUp(r.progress.level), 800); }
    if (r.result === "remembered") confetti(30);
    endRevise();
  } catch (e) {
    btn.disabled = false;
    out.innerHTML = ""; out.appendChild(rEl("p", "err small", e.message));
  }
}

document.addEventListener("DOMContentLoaded", () => {
  $("reviseBtn").onclick = checkMemory;
  $("reviseSkip").onclick = () => { $("reviseBox").classList.add("hidden"); $("stepArea").classList.remove("hidden"); };
});
