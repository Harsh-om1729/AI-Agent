"""DSA Guide: web server entry point.

Run:  uvicorn app.main:app --reload
Open: http://127.0.0.1:8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.db import init_db
<<<<<<< HEAD
from app.routers import auth, code, dsa, home, memory, method, notes, questions, sheets
=======
from app.routers import auth, code, dsa, home, questions
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))


@asynccontextmanager
async def lifespan(_app: FastAPI):
<<<<<<< HEAD
    try:
        # Use OS-trusted certificates (e.g. campus/corporate firewall CAs in macOS Keychain) when available.
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    init_db()  # creates the SQLite tables the first time
    yield


app = FastAPI(title="DSA Guide", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(dsa.router)
app.include_router(code.router)
app.include_router(home.router)
app.include_router(questions.router)
<<<<<<< HEAD
app.include_router(sheets.router)
app.include_router(notes.router)
app.include_router(method.router)
app.include_router(memory.router)
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
app.mount("/static", StaticFiles(directory=config.WEB_DIR / "static"), name="static")


@app.middleware("http")
async def no_stale_files(request, call_next):
    """Browsers must re-check our JS/CSS each time (cheap 304 if unchanged), so students
    always get the newest version right after we update the app."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(config.WEB_DIR / "index.html")
