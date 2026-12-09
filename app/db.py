"""SQLite database: one file, no server. Tables are created on startup.

Use it like this:
    with get_db() as db:
        db.execute("SELECT ...")
It commits when the block ends, or rolls back if there was an error.
"""
<<<<<<< HEAD
import re
import sqlite3
import threading
import time
=======
import sqlite3
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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

<<<<<<< HEAD
-- Doubt helper (RAG): small pieces of our checked questions + their embeddings ----
CREATE TABLE IF NOT EXISTS chunks (                -- built by scripts/build_index.py
    id          INTEGER PRIMARY KEY,
    question_id TEXT REFERENCES questions(id),     -- a guided question, or NULL when the chunk is from the problem list
    problem_id  TEXT,                              -- a revision problem (problems.id), or NULL
    kind        TEXT,                              -- overview | key_points | steps (questions); overview | key_points (problems)
    text        TEXT,                              -- never hidden tests, brute code or full solution
    embedding   BLOB,                              -- float32 vector, length 1
    updated_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_chunks_question ON chunks(question_id);

=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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

<<<<<<< HEAD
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
=======
CREATE TABLE IF NOT EXISTS reviews (               -- revision engine (Week 4)
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL REFERENCES questions(id),
    box         INTEGER NOT NULL DEFAULT 0,
    due_on      TEXT NOT NULL,
    last_result TEXT,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, question_id)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD
    fail_json   TEXT,                               -- the first failing test {input, expected, got, error}
=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_submissions_user ON submissions(user_id, question_id);

<<<<<<< HEAD
CREATE TABLE IF NOT EXISTS doubt_log (               -- one row per doubt asked (daily limit)
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    found       INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_doubt_log_user ON doubt_log(user_id, created_at);

=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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

<<<<<<< HEAD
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

=======
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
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
<<<<<<< HEAD

-- The study method: revisit hard problems after 1, 3, 7 days; a notebook of mistakes ---------
CREATE TABLE IF NOT EXISTS revisits (
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_key     TEXT NOT NULL,                   -- q:<question id> | w:<pasted problem key>
    title        TEXT NOT NULL,
    question_id  TEXT,
    problem_text TEXT,                            -- pasted problems: to make the steps again
    stage        INTEGER NOT NULL DEFAULT 0,      -- revisits done: 0, 1, 2; 3 = mastered
    due_on       TEXT NOT NULL,                   -- YYYY-MM-DD (India) of the next revisit
    started_on   TEXT NOT NULL,                   -- the day it was marked hard
    last_done    TEXT,                            -- India day of the last revisit done
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (user_id, item_key)
);
CREATE TABLE IF NOT EXISTS mistakes (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_key    TEXT,                             -- the problem it happened on (empty = general)
    title       TEXT,
    question_id TEXT,
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mistakes_user ON mistakes(user_id, id);

-- Revise mode (pseudo_check), tutor, tips ----------------------------------------------------
CREATE TABLE IF NOT EXISTS missed_points (            -- the student's mistake index: key points missed in Revise mode
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    title       TEXT NOT NULL,
    pattern     TEXT NOT NULL,
    point       TEXT NOT NULL,
    embedding   BLOB,                                -- float32, length 1 (to find "the same" mistake in other questions)
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_missed_user ON missed_points(user_id, pattern);
CREATE TABLE IF NOT EXISTS revise_log (               -- one row per Revise mode answer
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    result      TEXT NOT NULL,                       -- remembered | partly | forgot
    hit         INTEGER NOT NULL,
    total       INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mistake_tips (             -- made by the mistake_tip prompt, shown on Home
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    point       TEXT NOT NULL,
    count       INTEGER NOT NULL,
    tip         TEXT NOT NULL,
    practice    TEXT NOT NULL,
    dismissed   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tutor_state (              -- hint ladder level per student per question
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    hint_level  INTEGER NOT NULL DEFAULT 0,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (user_id, question_id)
);

-- Revision-first DSA (DSA.md, 2026-11-12): "Solve anywhere, revise here." ----------
CREATE TABLE IF NOT EXISTS problems (                  -- our list of popular problems: title + link + OUR key points
    id          TEXT PRIMARY KEY,                     -- e.g. two-sum
    title       TEXT NOT NULL,
    link        TEXT NOT NULL,
    topic       TEXT NOT NULL,
    pattern     TEXT NOT NULL,
    difficulty  TEXT NOT NULL,
    data_json   TEXT NOT NULL,                        -- the whole problem file (summary, key_points, recall)
    checked     INTEGER NOT NULL DEFAULT 0,
    order_no    INTEGER NOT NULL DEFAULT 0,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_problems (             -- one row per problem a student solved somewhere
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    problem_id  TEXT,                                 -- our list (NULL for a custom problem)
    custom_json TEXT,                                 -- custom: {title, link, topic, pattern, summary, key_points, approach}
    box         INTEGER NOT NULL DEFAULT 0,           -- 0-4 -> next gap 1, 3, 7, 15, 30 days
    due_on      TEXT NOT NULL,                        -- India day
    status      TEXT NOT NULL DEFAULT 'new',          -- new | remembered | partly | forgot (last result)
    first_rating TEXT NOT NULL,                       -- easy | hints | struggled
    reviews     INTEGER NOT NULL DEFAULT 0,
    last_review TEXT,
    created_at  TEXT NOT NULL,
    UNIQUE (user_id, problem_id)
);
CREATE INDEX IF NOT EXISTS idx_up_due ON user_problems(user_id, due_on);
CREATE TABLE IF NOT EXISTS memory_reviews (            -- one row per revision (write-the-approach or 30-second recall)
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    up_id       INTEGER NOT NULL REFERENCES user_problems(id) ON DELETE CASCADE,
    mode        TEXT NOT NULL,                        -- write | recall
    result      TEXT NOT NULL,                        -- remembered | partly | forgot
    box_before  INTEGER NOT NULL,
    box_after   INTEGER NOT NULL,
    day         TEXT NOT NULL,                        -- India day
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mr_user_day ON memory_reviews(user_id, day);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id      INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    daily_cap    INTEGER NOT NULL DEFAULT 5,
    remind_hour  INTEGER,                             -- 0-23 India time; NULL = no reminder
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (                   -- "Report a mistake" on a problem
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    problem_id  TEXT NOT NULL,
    body        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  TEXT NOT NULL
);
"""

# Columns added after the first launch: old databases get them here (CREATE TABLE IF NOT EXISTS skips old tables).
MIGRATIONS = [("submissions", "fail_json", "TEXT"), ("chunks", "problem_id", "TEXT")]


_SERIAL_TABLES = {
    "users", "chunks", "attempts", "xp_events", "code_runs", "submissions",
    "doubt_log", "sheet_items", "llm_usage", "mistakes", "missed_points",
    "revise_log", "mistake_tips", "user_problems", "memory_reviews", "reports",
}
_INSERT_RE = re.compile(r"^\s*INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", re.IGNORECASE)


def _to_pg_placeholders(sql: str) -> str:
    """Replace SQLite '?' placeholders outside single-quoted literals with '%s' and escape literal '%' for psycopg."""
    out, in_quote, i, n = [], False, 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            if in_quote and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 1
            else:
                in_quote = not in_quote
        elif ch == "%" :
            out.append("%%")
        elif ch == "?" and not in_quote:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _pg_schema(schema: str) -> str:
    pg = re.sub(r"\bid\s+INTEGER PRIMARY KEY\b", "id SERIAL PRIMARY KEY", schema)
    return re.sub(r"\bBLOB\b", "BYTEA", pg)


def _split_pg_statements(script: str) -> list[str]:
    cleaned = re.sub(r"--[^\n]*", "", script)
    return [s.strip() for s in cleaned.split(";") if s.strip()]


class PgCursor:
    """Minimal sqlite3.Cursor-compatible wrapper around a psycopg cursor."""

    def __init__(self, cur, lastrowid: int | None = None):
        self._cur = cur
        self.lastrowid = lastrowid
        self.rowcount = cur.rowcount

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    def __iter__(self):
        return iter(self._cur)


class PgConnection:
    """Minimal sqlite3.Connection-compatible wrapper around a psycopg connection."""

    backend = "postgres"

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql: str, params=()) -> PgCursor:
        pg_sql = _to_pg_placeholders(sql)
        m = _INSERT_RE.match(pg_sql)
        added_returning = False
        if m and m.group(1).lower() in _SERIAL_TABLES and "returning" not in pg_sql.lower():
            pg_sql = pg_sql.rstrip().rstrip(";") + " RETURNING id"
            added_returning = True
        cur = self._conn.execute(pg_sql, tuple(params) if params else ())
        lastrowid = None
        if added_returning:
            row = cur.fetchone()
            lastrowid = row["id"] if row else None
        return PgCursor(cur, lastrowid=lastrowid)

    def executescript(self, script: str) -> None:
        for stmt in _split_pg_statements(script):
            self._conn.execute(stmt)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def is_postgres(db) -> bool:
    return getattr(db, "backend", "sqlite") == "postgres"


def ist_day_expr(db, col: str = "created_at") -> str:
    """SQL expression returning YYYY-MM-DD in India time for a UTC ISO timestamp column."""
    if is_postgres(db):
        return f"to_char({col}::timestamptz AT TIME ZONE 'Asia/Kolkata', 'YYYY-MM-DD')"
    return f"date({col}, '+330 minutes')"


def least_fn(db) -> str:
    return "LEAST" if is_postgres(db) else "MIN"


def greatest_fn(db) -> str:
    return "GREATEST" if is_postgres(db) else "MAX"

=======
"""

>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))

def now() -> str:
    """Current time in UTC as text, e.g. 2026-11-09T10:15:00+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


<<<<<<< HEAD
_pg_local = threading.local()
_PG_PING_AFTER_SEC = 30.0


def _drop_pg_conn() -> None:
    conn = getattr(_pg_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
    _pg_local.conn = None
    _pg_local.url = None
    _pg_local.last_used = 0.0


def _pg_connect(url: str) -> PgConnection:
    conn = getattr(_pg_local, "conn", None)
    if conn is not None and getattr(_pg_local, "url", None) == url:
        raw = conn._conn
        if not raw.closed and not raw.broken:
            if time.monotonic() - getattr(_pg_local, "last_used", 0.0) <= _PG_PING_AFTER_SEC:
                return conn
            try:
                raw.execute("SELECT 1")
                raw.commit()
                _pg_local.last_used = time.monotonic()
                return conn
            except Exception:
                _drop_pg_conn()
        else:
            _drop_pg_conn()

    import psycopg
    from psycopg.rows import dict_row

    # prepare_threshold=None disables prepared statements for Supabase Transaction Pooler (port 6543).
    conn = PgConnection(psycopg.connect(url, row_factory=dict_row, prepare_threshold=None, connect_timeout=10))
    _pg_local.conn = conn
    _pg_local.url = url
    _pg_local.last_used = time.monotonic()
    return conn


def connect():
    url = config.database_url()
    if url:
        return _pg_connect(url)
    conn = sqlite3.connect(config.db_path(), timeout=30.0)
    conn.row_factory = sqlite3.Row          # rows behave like dicts: row["name"]
    conn.execute("PRAGMA busy_timeout = 30000")
=======
def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path())
    conn.row_factory = sqlite3.Row          # rows behave like dicts: row["name"]
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
<<<<<<< HEAD
        try:
            conn.rollback()
        except Exception:
            if is_postgres(conn):
                _drop_pg_conn()
            raise
        if is_postgres(conn) and (conn._conn.closed or conn._conn.broken):
            _drop_pg_conn()
        raise
    finally:
        if is_postgres(conn):
            if getattr(_pg_local, "conn", None) is conn:
                _pg_local.last_used = time.monotonic()
        else:
            conn.close()


def init_db() -> None:
    if not config.database_url():
        config.db_path().parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        if is_postgres(db):
            # Fast path on serverless cold starts: skip CREATE TABLE + ALTER round-trips if already initialized.
            ready = db.execute("SELECT to_regclass('public.reports') AS t").fetchone()["t"]
            if not ready:
                db.executescript(_pg_schema(SCHEMA))
                for table, column, kind in MIGRATIONS:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {kind}")
        else:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(SCHEMA)
            for table, column, kind in MIGRATIONS:
                if column not in {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
=======
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    config.db_path().parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.executescript(SCHEMA)
>>>>>>> 3869876 (Add AI Placement Guide app (DSA module))
