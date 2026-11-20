"""All database reads and writes. Every query uses ? placeholders (no string-built SQL
for values). Each write function commits its own transaction."""

import sqlite3
from datetime import datetime, timezone

from .constants import LESSON_IDS, MAX_HISTORY_PER_TABLE

# Table names are only ever taken from this fixed list, never from user input.
_PRUNABLE = ("url_checks", "file_checks", "password_checks", "quiz_results", "activity")


class CapacityError(Exception):
    """The server holds the maximum number of anonymous clients."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _check_table(table: str) -> None:
    if table not in _PRUNABLE:  # a real check (assert can be disabled with python -O)
        raise ValueError("unknown table")


def _prune(conn, table: str, client_id: int) -> None:
    _check_table(table)
    # Table name is checked against a fixed list above; values use ? placeholders.
    sql = (
        f"DELETE FROM {table} WHERE client_id = ? AND id NOT IN "  # noqa: S608
        f"(SELECT id FROM {table} WHERE client_id = ? ORDER BY id DESC LIMIT ?)"
    )
    conn.execute(sql, (client_id, client_id, MAX_HISTORY_PER_TABLE))


def _log(conn, client_id: int, text: str) -> None:
    conn.execute(
        "INSERT INTO activity (client_id, text, created_at) VALUES (?, ?, ?)",
        (client_id, text, _now()),
    )
    _prune(conn, "activity", client_id)


# ---- clients -------------------------------------------------------------------------

def get_or_create_client(conn: sqlite3.Connection, token_hash: str, max_clients: int) -> int:
    row = conn.execute("SELECT id FROM clients WHERE token_hash = ?", (token_hash,)).fetchone()
    if row:
        return row["id"]
    count = conn.execute("SELECT COUNT(*) AS n FROM clients").fetchone()["n"]
    if count >= max_clients:
        raise CapacityError("client limit reached")
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO clients (token_hash, created_at) VALUES (?, ?)",
            (token_hash, _now()),
        )
    return conn.execute("SELECT id FROM clients WHERE token_hash = ?", (token_hash,)).fetchone()["id"]


def delete_client_data(conn: sqlite3.Connection, client_id: int) -> None:
    with conn:  # ON DELETE CASCADE removes every related row
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))


# ---- URL checks ----------------------------------------------------------------------

def record_url_check(conn, client_id: int, url: str, risk: str, score: int) -> None:
    with conn:
        conn.execute(
            "INSERT INTO url_checks (client_id, url, risk, score, created_at) VALUES (?, ?, ?, ?, ?)",
            (client_id, url, risk, score, _now()),
        )
        _prune(conn, "url_checks", client_id)
        _log(conn, client_id, f"Analyzed a URL: {risk} risk")


def list_url_checks(conn, client_id: int, limit: int) -> list[dict]:
    rows = conn.execute(
        "SELECT url, risk, score, created_at FROM url_checks WHERE client_id = ? ORDER BY id DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# ---- file checks ---------------------------------------------------------------------

def record_file_check(conn, client_id: int, name: str, size: int, sha256: str, result: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO file_checks (client_id, name, size, sha256, result, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (client_id, name, size, sha256, result, _now()),
        )
        _prune(conn, "file_checks", client_id)
        _log(conn, client_id, f"File check ({result}): {name}")


def list_file_checks(conn, client_id: int, limit: int) -> list[dict]:
    rows = conn.execute(
        "SELECT name, size, sha256, result, created_at FROM file_checks WHERE client_id = ? ORDER BY id DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# ---- password checks (score and label only) ------------------------------------------

def record_password_check(conn, client_id: int, score: int, label: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO password_checks (client_id, score, label, created_at) VALUES (?, ?, ?, ?)",
            (client_id, score, label, _now()),
        )
        _prune(conn, "password_checks", client_id)
        _log(conn, client_id, f"Checked a password: {label} ({score}/100)")


def list_password_checks(conn, client_id: int, limit: int) -> list[dict]:
    rows = conn.execute(
        "SELECT score, label, created_at FROM password_checks WHERE client_id = ? ORDER BY id DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# ---- quiz results --------------------------------------------------------------------

def record_quiz_result(conn, client_id: int, set_id: str, set_title: str, score: int, total: int) -> None:
    with conn:
        conn.execute(
            "INSERT INTO quiz_results (client_id, set_id, set_title, score, total, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (client_id, set_id, set_title, score, total, _now()),
        )
        _prune(conn, "quiz_results", client_id)
        _log(conn, client_id, f'Finished "{set_title}": {score}/{total}')


def list_quiz_results(conn, client_id: int, limit: int) -> list[dict]:
    rows = conn.execute(
        "SELECT set_id, set_title, score, total, created_at FROM quiz_results "
        "WHERE client_id = ? ORDER BY id DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# ---- lessons -------------------------------------------------------------------------

def set_lesson(conn, client_id: int, lesson_id: str, completed: bool) -> None:
    with conn:
        if completed:
            cur = conn.execute(
                "INSERT OR IGNORE INTO lesson_progress (client_id, lesson_id, completed_at) VALUES (?, ?, ?)",
                (client_id, lesson_id, _now()),
            )
            if cur.rowcount:
                _log(conn, client_id, f"Completed lesson: {lesson_id}")
        else:
            conn.execute(
                "DELETE FROM lesson_progress WHERE client_id = ? AND lesson_id = ?",
                (client_id, lesson_id),
            )


def list_completed_lessons(conn, client_id: int) -> list[str]:
    rows = conn.execute(
        "SELECT lesson_id FROM lesson_progress WHERE client_id = ? ORDER BY completed_at, lesson_id",
        (client_id,),
    ).fetchall()
    known = set(LESSON_IDS)
    return [r["lesson_id"] for r in rows if r["lesson_id"] in known]


# ---- dashboard -----------------------------------------------------------------------

def list_activity(conn, client_id: int, limit: int) -> list[dict]:
    rows = conn.execute(
        "SELECT text, created_at FROM activity WHERE client_id = ? ORDER BY id DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def dashboard_summary(conn, client_id: int) -> dict:
    def count(table: str) -> int:
        _check_table(table)
        sql = f"SELECT COUNT(*) AS n FROM {table} WHERE client_id = ?"  # noqa: S608  (checked above)
        return conn.execute(sql, (client_id,)).fetchone()["n"]

    quizzes = conn.execute(
        "SELECT score, total FROM quiz_results WHERE client_id = ?", (client_id,)
    ).fetchall()
    average = None
    if quizzes:
        average = round(sum(q["score"] / q["total"] for q in quizzes) / len(quizzes) * 100)

    url_n, file_n, pw_n = count("url_checks"), count("file_checks"), count("password_checks")
    return {
        "completed_checks": url_n + file_n + pw_n,
        "url_checks": url_n,
        "file_checks": file_n,
        "password_checks": pw_n,
        "quizzes_taken": len(quizzes),
        "average_quiz_percent": average,
        "lessons_completed": len(list_completed_lessons(conn, client_id)),
        "lessons_total": len(LESSON_IDS),
        "recent_activity": list_activity(conn, client_id, 10),
    }
