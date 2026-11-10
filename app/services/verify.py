"""Run OUR OWN reference code (written by the question generator) to prove test outputs.

DEV / CONTENT PIPELINE ONLY: used by scripts/pregenerate.py on the owner's laptop.
Student code is NEVER run here; students' code goes to Judge0 (see code_runner.py).

Safety for generated code: separate process, isolated mode (-I), empty temp folder,
no API keys in the environment, a CPU/time limit and a memory limit.
"""
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass

TIME_LIMIT = 5        # seconds per run
MEMORY_LIMIT = 1 << 30  # 1 GB


@dataclass
class RunResult:
    ok: bool
    out: str
    error: str = ""


def _limits():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (TIME_LIMIT, TIME_LIMIT))
        try:
            resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))
        except (ValueError, OSError):
            pass  # macOS doesn't support a memory limit this way; the time limit still applies
    except ImportError:
        pass      # Windows: no resource module; the timeout below still applies


def run_python(code: str, stdin: str) -> RunResult:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "main.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONHASHSEED": "0", "PYTHONIOENCODING": "utf-8"}
        try:
            p = subprocess.run(
                [sys.executable, "-I", path], input=stdin, capture_output=True, text=True,
                timeout=TIME_LIMIT + 1, cwd=tmp, env=env,
                preexec_fn=_limits if os.name == "posix" else None,
            )
        except subprocess.TimeoutExpired:
            return RunResult(False, "", f"too slow: more than {TIME_LIMIT} s")
        if p.returncode != 0:
            lines = (p.stderr or "").strip().splitlines()
            where = next((ln.strip() for ln in reversed(lines) if ln.strip().startswith("File ")), "")
            return RunResult(False, p.stdout, f"crashed: {lines[-1] if lines else 'unknown error'} ({where})"[:300])
        return RunResult(True, p.stdout)


def normalize(text: str) -> str:
    """Compare outputs ignoring extra spaces/newlines at line level: '1  2\\n' == '1 2'."""
    lines = [" ".join(line.split()) for line in str(text).strip().splitlines()]
    return "\n".join(lines).strip()


def same(a: str, b: str) -> bool:
    return normalize(a) == normalize(b)
