import pytest


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Every test gets its own empty database file, and no real API keys."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    from app.db import init_db

    init_db()
    yield
