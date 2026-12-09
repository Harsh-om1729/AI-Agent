"""One command to start the app:   python3 run.py

It sets everything up for you:
  1. Makes the .venv folder (first time only).
  2. Installs the packages from requirements.txt (first time, or when it changes).
  3. Starts the server inside .venv and prints the link to open.
"""
import hashlib
import os
<<<<<<< HEAD
import socket
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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


<<<<<<< HEAD
def port_is_free(port: int) -> bool:
    """True if nothing is listening on this port on our computer."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def pick_port(start: int) -> int:
    """Use the wanted port, or the next free one if it is busy."""
    for port in range(start, start + 50):
        if port_is_free(port):
            if port != start:
                print(f"Port {start} is busy (another app or an old copy of this one), so using {port}.")
                print(f"     To free {start}:  lsof -ti tcp:{start} | xargs kill\n")
            return port
    sys.exit(f"Ports {start}-{start + 49} are all busy. Close some apps and try again.")


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
def main() -> None:
    os.chdir(ROOT)
    setup()
    if Path(sys.prefix).resolve() != VENV.resolve():
        # Restart this script with the .venv Python, which has all the packages.
        os.execv(str(PY), [str(PY), str(ROOT / "run.py"), *sys.argv[1:]])

    if not (ROOT / ".env").exists():
        print("Tip: no .env file yet, so the app runs in DEMO mode (Two Sum only).")
        print("     Copy .env.example to .env and add a free key to use your own problems.\n")
<<<<<<< HEAD
    port = pick_port(PORT)
    print(f"Open this in your browser:  http://127.0.0.1:{port}\n(Press Ctrl+C to stop)\n")

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=port, reload=True, reload_dirs=["app", "web"])
=======
    print(f"Open this in your browser:  http://127.0.0.1:{PORT}\n(Press Ctrl+C to stop)\n")

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=PORT, reload=True)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


if __name__ == "__main__":
    main()
