/* Runs the student's Python INSIDE THEIR OWN BROWSER (Pyodide = Python compiled for browsers).
   Nothing is sent to our server. It lives in a worker so the page can stop it if the code never ends. */
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
importScripts(PYODIDE + "pyodide.js");

let traceFn = null;
const ready = (async () => {
  const py = await loadPyodide({ indexURL: PYODIDE });
  const src = await (await fetch("/static/dryrun_tracer.py", { cache: "no-cache" })).text();
  py.runPython(src);
  traceFn = py.globals.get("trace");
  postMessage({ type: "ready" });
})().catch(err => postMessage({ type: "fail", message: String(err && err.message || err) }));

onmessage = async (e) => {
  await ready;
  if (!traceFn) return;
  try { postMessage({ type: "done", json: traceFn(e.data.code, e.data.stdin, e.data.maxSteps) }); }
  catch (err) { postMessage({ type: "fail", message: String(err && err.message || err) }); }
};
