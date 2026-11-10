"""SQLite database: one file, no server. Tables are created on startup.

Use it like this:
    with get_db() as db:
        db.execute("SELECT ...")
It commits when the block ends, or rolls back if there was an error.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from app import config

SCHEMA = """
-- Accounts and logins ------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,           -- we store a hash, never the raw token
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Syllabus: topic -> pattern -> family -> question (filled in Week 2) -------
CREATE TABLE IF NOT EXISTS topics (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, order_no INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patterns (
    id TEXT PRIMARY KEY, topic_id TEXT NOT NULL REFERENCES topics(id),
    name TEXT NOT NULL, order_no INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS families (
    id TEXT PRIMARY KEY, pattern_id TEXT NOT NULL REFERENCES patterns(id),
    name TEXT NOT NULL, order_no INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id              TEXT PRIMARY KEY,      -- e.g. arr-hash-complement-01
    family_id       TEXT REFERENCES families(id),
    order_in_family INTEGER NOT NULL DEFAULT 1,
    difficulty      TEXT NOT NULL,
    title           TEXT NOT NULL,
    data_json       TEXT NOT NULL,         -- full question JSON (see PLACEMENT_GUIDE.md section 7)
    checked         INTEGER NOT NULL DEFAULT 0,
    updated_at      TEXT NOT NULL
);

-- Doubt helper (RAG): small pieces of our checked questions + their embeddings ----
CREATE TABLE IF NOT EXISTS chunks (                -- built by scripts/build_index.py
    id          INTEGER PRIMARY KEY,
    question_id TEXT REFERENCES questions(id),
    kind        TEXT,                              -- overview | key_points | steps
    text        TEXT,                              -- never hidden tests, brute code or full solution
    embedding   BLOB,                              -- float32 vector, length 1
    updated_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_chunks_question ON chunks(question_id);

-- What each student did ------------------------------------------------------
CREATE TABLE IF NOT EXISTS attempts (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id  TEXT REFERENCES questions(id),  -- empty for pasted problems
    title        TEXT NOT NULL,
    difficulty   TEXT,
    problem_text TEXT,
    steps_json   TEXT NOT NULL,                  -- per step: used_hint, wrong_tries
    steps_total  INTEGER NOT NULL,
    hints_used   INTEGER NOT NULL,
    wrong_tries  INTEGER NOT NULL,
    xp           INTEGER NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts(user_id, created_at);

CREATE TABLE IF NOT EXISTS recall (                -- revision engine: spaced recall quiz per sheet item
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_key    TEXT NOT NULL,                     -- q:<syllabus question id> | m:<sheet_items.id>
    box         INTEGER NOT NULL DEFAULT 0,        -- 0-4 -> comes back after 1, 3, 7, 15, 30 days
    due_on      TEXT NOT NULL,                     -- YYYY-MM-DD, India time
    last_result TEXT,                              -- right | wrong
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, item_key)
);
CREATE TABLE IF NOT EXISTS notes (                 -- the student's own notes (markdown), one per key
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    note_key   TEXT NOT NULL,                      -- q:<question id> | p:<pattern id> | m:<sheet_items.id> | w:<pasted problem key>
    body       TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, note_key)
);
CREATE TABLE IF NOT EXISTS xp_events (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount     INTEGER NOT NULL,
    reason     TEXT NOT NULL,
    attempt_id INTEGER REFERENCES attempts(id),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_xp_user ON xp_events(user_id);
CREATE TABLE IF NOT EXISTS streaks (
    user_id  INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    current  INTEGER NOT NULL DEFAULT 0,
    best     INTEGER NOT NULL DEFAULT 0,
    last_day TEXT                                   -- YYYY-MM-DD of last practice
);
CREATE TABLE IF NOT EXISTS readiness (             -- readiness score (Week 8)
    user_id      INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    score        INTEGER NOT NULL DEFAULT 0,
    details_json TEXT,
    updated_at   TEXT NOT NULL
);

-- Student's own work on a problem: code + drawing, saved per problem -----------
CREATE TABLE IF NOT EXISTS workspaces (
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    problem_key  TEXT NOT NULL,                   -- e.g. two-sum-1a2b3c (title + hash of statement)
    title        TEXT NOT NULL,
    language     TEXT,
    code         TEXT,
    drawing_json TEXT,                            -- Excalidraw elements
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (user_id, problem_key)
);
CREATE TABLE IF NOT EXISTS code_runs (               -- one row per Run click (daily limit)
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    language   TEXT NOT NULL,
    ok         INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_code_runs_user ON code_runs(user_id, created_at);

CREATE TABLE IF NOT EXISTS submissions (             -- Run (sample tests) / Submit (hidden tests)
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL REFERENCES questions(id),
    kind        TEXT NOT NULL,                      -- run | submit
    passed      INTEGER NOT NULL,
    total       INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_submissions_user ON submissions(user_id, question_id);

CREATE TABLE IF NOT EXISTS doubt_log (               -- one row per doubt asked (daily limit)
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    found       INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_doubt_log_user ON doubt_log(user_id, created_at);

-- Home screen: time spent and "what to build next" votes -----------------------
CREATE TABLE IF NOT EXISTS time_log (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    day     TEXT NOT NULL,                         -- YYYY-MM-DD, India time
    seconds INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);
CREATE TABLE IF NOT EXISTS module_votes (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    module     TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Sheet Tracker: our sheet (syllabus) + "My Sheet" (student's own LeetCode links) ----
CREATE TABLE IF NOT EXISTS sheet_items (             -- My Sheet: title + link only, never statements
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    topic      TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT '',          -- Easy | Medium | Hard | '' (not set)
    url        TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, url)
);
CREATE TABLE IF NOT EXISTS sheet_progress (          -- one row per item the student touched
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_key   TEXT NOT NULL,                     -- q:<syllabus question id> | m:<sheet_items.id>
    status     TEXT NOT NULL DEFAULT 'todo',      -- todo | done | revise
    updated_at TEXT NOT NULL,                     -- (notes live in the notes table)
    PRIMARY KEY (user_id, item_key)
);

-- AI bookkeeping ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS llm_cache (               -- same request -> no new AI call
    key           TEXT PRIMARY KEY,
    prompt        TEXT NOT NULL,
    response_json TEXT NOT NULL,
    provider      TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_usage (               -- one row per provider try
    id         INTEGER PRIMARY KEY,
    prompt     TEXT NOT NULL,
    provider   TEXT NOT NULL,
    model      TEXT NOT NULL,
    ok         INTEGER NOT NULL,
    tries      INTEGER NOT NULL,
    ms         INTEGER NOT NULL,
    error      TEXT,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    """Current time in UTC as text, e.g. 2026-11-09T10:15:00+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path())
    conn.row_factory = sqlite3.Row          # rows behave like dicts: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    config.db_path().parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.executescript(SCHEMA)
