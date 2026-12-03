"""SQLite setup. Only hashes, scores and history are stored. Never passwords or file contents."""

import contextlib
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash  TEXT NOT NULL UNIQUE,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS url_checks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    url         TEXT NOT NULL,
    risk        TEXT NOT NULL CHECK (risk IN ('Low', 'Medium', 'High')),
    score       INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS file_checks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    size        INTEGER NOT NULL CHECK (size >= 0),
    sha256      TEXT NOT NULL CHECK (length(sha256) = 64),
    result      TEXT NOT NULL CHECK (result IN ('Hashed', 'Match', 'Mismatch')),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS password_checks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    score       INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    label       TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_results (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    set_id      TEXT NOT NULL,
    set_title   TEXT NOT NULL,
    score       INTEGER NOT NULL CHECK (score >= 0),
    total       INTEGER NOT NULL CHECK (total > 0),
    created_at  TEXT NOT NULL,
    CHECK (score <= total)
);

CREATE TABLE IF NOT EXISTS lesson_progress (
    client_id    INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    lesson_id    TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    PRIMARY KEY (client_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS activity (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id   INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_url_checks_client ON url_checks(client_id, id);
CREATE INDEX IF NOT EXISTS idx_file_checks_client ON file_checks(client_id, id);
CREATE INDEX IF NOT EXISTS idx_password_checks_client ON password_checks(client_id, id);
CREATE INDEX IF NOT EXISTS idx_quiz_results_client ON quiz_results(client_id, id);
CREATE INDEX IF NOT EXISTS idx_activity_client ON activity(client_id, id);
"""


def connect(path: str) -> sqlite3.Connection:
    # check_same_thread=False: FastAPI may use a request's connection from another worker
    # thread. Each connection is used by exactly one request, so this is safe.
    conn = sqlite3.connect(path, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


class DatabaseInitError(RuntimeError):
    """The database file cannot be created or opened (message is safe to log and says how to fix it)."""


def init_db(path: str) -> None:
    """Create the parent folder and the tables. Raises DatabaseInitError with a clear hint on failure."""
    hint = (
        f"Cannot create or open the SQLite database at '{path}'. "
        "Set DATABASE_PATH to a writable location. On Vercel only /tmp is writable "
        "(DATABASE_PATH=/tmp/cyberguard.db), and it is temporary storage."
    )
    try:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        conn = connect(path)
        try:
            if path != ":memory:":
                # some file systems cannot do WAL; the default journal works too
                with contextlib.suppress(sqlite3.OperationalError):
                    conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()
    except (OSError, sqlite3.OperationalError) as exc:
        raise DatabaseInitError(f"{hint} Reason: {exc}") from exc
