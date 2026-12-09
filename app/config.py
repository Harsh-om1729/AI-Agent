"""All settings in one place. Values come from the .env file (see .env.example)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env(path: Path) -> None:
    """Read KEY=value lines from .env (works even if python-dotenv isn't installed)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        return
    load_dotenv(path)


_load_env(ROOT / ".env")

DATA_DIR = ROOT / "data"
WEB_DIR = ROOT / "web"

# Login sessions
COOKIE_NAME = "session"
SESSION_DAYS = 30
<<<<<<< HEAD
# Set COOKIE_SECURE=1 in .env when the site runs on https (enabled automatically on Vercel).
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1" if os.getenv("VERCEL") else "0") == "1"
=======
# Set COOKIE_SECURE=1 in .env when the site runs on https (after deploying).
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


def db_path() -> Path:
    """Where the SQLite file lives. Tests point DB_PATH at a temporary file."""
    return Path(os.getenv("DB_PATH", str(DATA_DIR / "app.db")))


<<<<<<< HEAD
def database_url() -> str | None:
    """PostgreSQL/Supabase URL when set (e.g. on Vercel). None = use local SQLite."""
    return os.getenv("DATABASE_URL", "").strip() or None


=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
# Free LLM providers (all speak the OpenAI format), tried in this order.
# Only providers that have a key in .env are used.
PROVIDER_SETTINGS = [
    ("groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", "GROQ_MODEL", "openai/gpt-oss-120b"),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "GEMINI_MODEL", "gemini-3.5-flash"),
    ("openrouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "OPENROUTER_MODEL", "google/gemma-4-31b-it:free"),
]
<<<<<<< HEAD


# The checker must not review its own work. When every OTHER provider is down, it uses this different
# model on the same provider (a different model family than the writer's).
CHECK_FALLBACK = ("groq", "GROQ_API_KEY", os.getenv("GROQ_CHECK_MODEL", "qwen/qwen3.8-27b"))

# Language of every AI explanation: "english" now, "hinglish" later (prompts/_shared_rules.txt).
LANGUAGE = os.getenv("LANGUAGE", "english")
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
