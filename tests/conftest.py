import pytest


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Every test gets its own empty database file, and no real API keys."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
<<<<<<< HEAD
    monkeypatch.delenv("DATABASE_URL", raising=False)
    # The real data/ folder may be empty (owner removed the old questions). Tests use fixed copies instead.
    from pathlib import Path
    from app import config
    monkeypatch.setattr(config, "DATA_DIR", Path(__file__).resolve().parent / "fixtures" / "data")
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    from app.db import init_db

    init_db()
    yield
