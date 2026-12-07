"""Unit tests for the PostgreSQL compatibility helpers in app/db.py (no live DB needed)."""
from app.db import (
    SCHEMA,
    PgConnection,
    _pg_schema,
    _split_pg_statements,
    _to_pg_placeholders,
    greatest_fn,
    is_postgres,
    ist_day_expr,
    least_fn,
)


class _FakeCur:
    def __init__(self, rows=None, rowcount=1):
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        out = list(self._rows)
        self._rows.clear()
        return out

    def __iter__(self):
        return iter(self._rows)


class _FakeRawPg:
    def __init__(self):
        self.calls = []
        self.committed = False
        self.rolled_back = False

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        if "RETURNING id" in sql:
            return _FakeCur([{"id": 42}], rowcount=1)
        return _FakeCur([{"n": 1}], rowcount=1)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


def test_to_pg_placeholders_ignores_string_literals():
    sql = "SELECT '?' AS q, id FROM users WHERE name = ? AND note != 'why?''s' AND reason LIKE 'add:%'"
    assert _to_pg_placeholders(sql) == "SELECT '?' AS q, id FROM users WHERE name = %s AND note != 'why?''s' AND reason LIKE 'add:%%'"


def test_psycopg_parses_like_percent_with_params():
    from psycopg._queries import PostgresQuery
    from psycopg.adapt import Transformer

    sql = _to_pg_placeholders("SELECT COALESCE(SUM(amount), 0) AS s FROM xp_events WHERE user_id = ? AND reason LIKE 'add:%' AND created_at >= ?")
    q = PostgresQuery(Transformer())
    q.convert(sql, (1, "2026-12-07T00:00:00+00:00"))
    assert b"LIKE 'add:%'" in q.query


def test_pg_schema_converts_serial_and_bytea_only():
    pg = _pg_schema(SCHEMA)
    assert "id SERIAL PRIMARY KEY" in pg
    assert "user_id  INTEGER PRIMARY KEY REFERENCES users(id)" in pg
    assert "embedding   BYTEA" in pg
    assert "BLOB" not in pg
    stmts = _split_pg_statements(pg)
    assert len(stmts) >= 20


def test_pg_connection_appends_returning_id_only_for_serial_tables():
    raw = _FakeRawPg()
    db = PgConnection(raw)
    assert is_postgres(db)
    assert least_fn(db) == "LEAST"
    assert greatest_fn(db) == "GREATEST"
    assert "Asia/Kolkata" in ist_day_expr(db)

    cur = db.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)", ("A", "a@b.c", "h", "t"))
    assert cur.lastrowid == 42
    assert raw.calls[-1][0].endswith("RETURNING id")
    assert "%s" in raw.calls[-1][0]

    cur2 = db.execute("INSERT INTO notes (user_id, note_key, body, updated_at) VALUES (?, ?, ?, ?)", (1, "k", "b", "t"))
    assert cur2.lastrowid is None
    assert "RETURNING id" not in raw.calls[-1][0]
