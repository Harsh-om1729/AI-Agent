/* Light / dark mode.
   No choice saved -> follow the phone/laptop setting. Tap 🌙/☀️ -> remember the choice. */
function isDark() {
  const t = document.documentElement.dataset.theme;
  if (t) return t === "dark";
  return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches;
}

function applyTheme() {
  const btn = document.getElementById("themeBtn");
  if (btn) btn.textContent = isDark() ? "☀️" : "🌙";
<<<<<<< HEAD
  // The code editor follows our paper colours by itself (app.css). The drawing board has its own theme.
=======
  // The code editor and the drawing board have their own themes.
  if (typeof editor !== "undefined" && editor) editor.setOption("theme", isDark() ? "material-darker" : "default");
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
  if (typeof drawRoot !== "undefined" && drawRoot && typeof mountDraw === "function") mountDraw();
}

function toggleTheme() {
  const next = isDark() ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("theme", next); } catch (e) { /* private mode: works for this visit only */ }
  applyTheme();
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("themeBtn").onclick = toggleTheme;
  applyTheme();
  if (window.matchMedia) matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyTheme);
});
