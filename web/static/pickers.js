/* Paper-style dropdowns. The browser's own <select> popup is grey and ignores our design, so every
   <select> on the page gets a drawn button + a paper list instead. The real <select> stays in the page
   (hidden): the rest of our code keeps reading .value and listening to "change" as before.
   - Setting select.value from code updates the button (we wrap the value setter).
   - Options added later (e.g. the topic list) update the list (MutationObserver).
   - Keyboard: Enter / Space / ↓ opens, ↑ ↓ move, Enter picks, Esc closes, typing a letter jumps. */

(function () {
  const VALUE = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
  let open = null;   // the picker whose list is showing

  function closeOpen(focusButton) {
    if (!open) return;
    open.list.hidden = true; open.button.setAttribute("aria-expanded", "false");
    if (focusButton) open.button.focus();
    open = null;
  }

  function enhance(sel) {
    if (sel.dataset.picker) return;
    sel.dataset.picker = "1";
    const wrap = document.createElement("span"); wrap.className = "picker";
    const button = document.createElement("button"); button.type = "button"; button.className = "pickbtn";
    button.setAttribute("aria-haspopup", "listbox"); button.setAttribute("aria-expanded", "false");
    const label = sel.getAttribute("aria-label"); if (label) button.setAttribute("aria-label", label);
    const text = document.createElement("span"); text.className = "picktext";
    button.appendChild(text);
    const list = document.createElement("ul"); list.className = "picklist"; list.setAttribute("role", "listbox"); list.hidden = true;
    if (label) list.setAttribute("aria-label", label);
    sel.parentNode.insertBefore(wrap, sel);
    wrap.append(sel, button, list);
    sel.classList.add("picker-native"); sel.tabIndex = -1; sel.setAttribute("aria-hidden", "true");
    const me = { sel, button, list };

    function paint() {
      const cur = sel.options[sel.selectedIndex];
      text.textContent = cur ? cur.textContent : "";
      list.innerHTML = "";
      [...sel.options].forEach((o, i) => {
        const li = document.createElement("li");
        li.setAttribute("role", "option"); li.tabIndex = -1; li.textContent = o.textContent;
        li.setAttribute("aria-selected", i === sel.selectedIndex ? "true" : "false");
        li.onclick = () => pick(i);
        list.appendChild(li);
      });
    }
    function pick(i) {
      const changed = i !== sel.selectedIndex;
      VALUE.set.call(sel, sel.options[i].value);
      paint(); closeOpen(true);
      if (changed) sel.dispatchEvent(new Event("change", { bubbles: true }));
    }
    function show() {
      if (open && open !== me) closeOpen(false);
      paint(); list.hidden = false; button.setAttribute("aria-expanded", "true"); open = me;
      list.classList.toggle("up", button.getBoundingClientRect().bottom + Math.min(320, list.scrollHeight) > innerHeight - 8);
      (list.children[Math.max(0, sel.selectedIndex)] || list.firstChild)?.focus();
    }
    const items = () => [...list.children];

    button.onclick = () => (list.hidden ? show() : closeOpen(true));
    button.onkeydown = (e) => { if (["ArrowDown", "ArrowUp"].includes(e.key)) { e.preventDefault(); show(); } };
    list.onkeydown = (e) => {
      const all = items(), at = all.indexOf(document.activeElement);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); all[Math.min(all.length - 1, Math.max(0, at + (e.key === "ArrowDown" ? 1 : -1)))].focus(); }
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (at >= 0) pick(at); }
      else if (e.key === "Escape") { e.preventDefault(); closeOpen(true); }
      else if (e.key === "Tab") closeOpen(false);
      else if (e.key.length === 1) {               // type a letter to jump to it
        const k = e.key.toLowerCase(), hit = all.find((li, i) => i > at && li.textContent.toLowerCase().startsWith(k)) || all.find(li => li.textContent.toLowerCase().startsWith(k));
        if (hit) hit.focus();
      }
    };
    // code that sets select.value (e.g. setLang, filters) keeps the button in step
    Object.defineProperty(sel, "value", { configurable: true, get() { return VALUE.get.call(this); }, set(v) { VALUE.set.call(this, v); paint(); } });
    new MutationObserver(paint).observe(sel, { childList: true, subtree: true, attributes: true });
    paint();
  }

  window.enhanceSelect = enhance;          // for selects made later by our code (e.g. "change topic")
  document.addEventListener("click", (e) => { if (open && !open.button.parentNode.contains(e.target)) closeOpen(false); });
  window.addEventListener("resize", () => closeOpen(false));
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("select").forEach(s => { if (!s.closest("#drawHost")) enhance(s); });
  });
})();
