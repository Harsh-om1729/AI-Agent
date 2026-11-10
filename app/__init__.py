"""DSA Guide backend package.

`uvicorn app:app` (the old start command) still works: asking this package for
`app` loads the real web app from app/main.py.
"""


def __getattr__(name):
    if name == "app":
        from app.main import app

        return app
    raise AttributeError(f"module 'app' has no attribute {name!r}")
