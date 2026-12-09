"""One command to start the app:   python3 run.py

It sets everything up for you:
  1. Makes the .venv folder (first time only).
  2. Installs the packages from requirements.txt (first time, or when it changes).
  3. Starts the server inside .venv and prints the link to open.
"""
import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQS = ROOT / "requirements.txt"
STAMP = VENV / ".requirements.sha256"
PORT = int(os.getenv("PORT", "8000"))


def setup() -> None:
    if not PY.exists():
        print("First run: making .venv (about 10 seconds)...")
        venv.create(VENV, with_pip=True)
    want = hashlib.sha256(REQS.read_bytes()).hexdigest()
    if not STAMP.exists() or STAMP.read_text().strip() != want:
        print("Installing packages (first run takes a minute)...")
        subprocess.check_call([str(PY), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(REQS)])
        STAMP.write_text(want)


def main() -> None:
    os.chdir(ROOT)
    setup()
    if Path(sys.prefix).resolve() != VENV.resolve():
        # Restart this script with the .venv Python, which has all the packages.
        os.execv(str(PY), [str(PY), str(ROOT / "run.py"), *sys.argv[1:]])

    if not (ROOT / ".env").exists():
        print("Tip: no .env file yet, so the app runs in DEMO mode (Two Sum only).")
        print("     Copy .env.example to .env and add a free key to use your own problems.\n")
    print(f"Open this in your browser:  http://127.0.0.1:{PORT}\n(Press Ctrl+C to stop)\n")

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=PORT, reload=True)


if __name__ == "__main__":
    main()
