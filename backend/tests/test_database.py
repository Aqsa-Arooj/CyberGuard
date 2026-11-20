import sqlite3

import pytest

from app import repository as repo
from app.constants import LESSON_IDS, MAX_HISTORY_PER_TABLE
from app.database import connect, init_db
from app.tokens import hash_token

HASH = "a" * 64


@pytest.fixture
def conn(tmp_path):
    path = str(tmp_path / "t.db")
    init_db(path)
    c = connect(path)
    yield c
    c.close()


def make_client(conn, name="x"):
    return repo.get_or_create_client(conn, hash_token(name * 40), 1000)


def test_schema_creates_all_tables(conn):
    names = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"clients", "url_checks", "file_checks", "password_checks", "quiz_results",
            "lesson_progress", "activity"} <= names


def test_no_table_can_hold_passwords_or_file_contents(conn):
    columns = {r[1] for t in ("url_checks", "file_checks", "password_checks", "quiz_results")
               for r in conn.execute(f"PRAGMA table_info({t})")}
    assert not {"password", "content", "contents", "data", "body", "file"} & columns


def test_client_is_created_once_and_only_the_hash_is_stored(conn):
    a = make_client(conn)
    assert make_client(conn) == a
    assert make_client(conn, "y") != a
    stored = [r["token_hash"] for r in conn.execute("SELECT token_hash FROM clients")]
    assert all(len(h) == 64 for h in stored) and ("x" * 40) not in stored


def test_client_limit_is_enforced(conn):
    repo.get_or_create_client(conn, "h1", 2)
    repo.get_or_create_client(conn, "h2", 2)
    with pytest.raises(repo.CapacityError):
        repo.get_or_create_client(conn, "h3", 2)
    assert repo.get_or_create_client(conn, "h1", 2)  # existing clients still work


def test_url_check_roundtrip_and_activity(conn):
    cid = make_client(conn)
    repo.record_url_check(conn, cid, "https://example.com/", "Low", 0)
    rows = repo.list_url_checks(conn, cid, 10)
    assert rows[0]["url"] == "https://example.com/" and rows[0]["risk"] == "Low"
    assert "URL" in repo.list_activity(conn, cid, 5)[0]["text"]


def test_users_cannot_see_each_others_data(conn):
    a, b = make_client(conn, "a"), make_client(conn, "b")
    repo.record_url_check(conn, a, "https://a.example/", "Low", 0)
    repo.record_file_check(conn, a, "f.txt", 3, HASH, "Hashed")
    repo.record_quiz_result(conn, a, "general", "T", 3, 7)
    repo.set_lesson(conn, a, "malware", True)
    assert repo.list_url_checks(conn, b, 10) == []
    assert repo.list_file_checks(conn, b, 10) == []
    assert repo.list_quiz_results(conn, b, 10) == []
    assert repo.list_completed_lessons(conn, b) == []
    assert repo.dashboard_summary(conn, b)["completed_checks"] == 0


def test_sql_injection_text_is_stored_as_plain_data(conn):
    cid = make_client(conn)
    nasty = "x'); DROP TABLE clients;--"
    repo.record_file_check(conn, cid, nasty, 1, HASH, "Hashed")
    assert repo.list_file_checks(conn, cid, 1)[0]["name"] == nasty
    assert conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 1


def test_history_is_capped_per_user(conn):
    cid, other = make_client(conn, "a"), make_client(conn, "b")
    repo.record_url_check(conn, other, "https://other.example/", "Low", 0)
    for i in range(MAX_HISTORY_PER_TABLE + 15):
        repo.record_url_check(conn, cid, f"https://e{i}.example/", "Low", 0)
    rows = repo.list_url_checks(conn, cid, 1000)
    assert len(rows) == MAX_HISTORY_PER_TABLE
    assert rows[0]["url"].endswith(f"e{MAX_HISTORY_PER_TABLE + 14}.example/")  # newest kept
    assert len(repo.list_url_checks(conn, other, 10)) == 1  # other user untouched


def test_database_rejects_invalid_values(conn):
    cid = make_client(conn)
    bad = [
        ("INSERT INTO url_checks (client_id,url,risk,score,created_at) VALUES (?,?,?,?,?)", (cid, "u", "Severe", 5, "t")),
        ("INSERT INTO url_checks (client_id,url,risk,score,created_at) VALUES (?,?,?,?,?)", (cid, "u", "Low", 500, "t")),
        ("INSERT INTO file_checks (client_id,name,size,sha256,result,created_at) VALUES (?,?,?,?,?,?)", (cid, "n", 1, "short", "Hashed", "t")),
        ("INSERT INTO quiz_results (client_id,set_id,set_title,score,total,created_at) VALUES (?,?,?,?,?,?)", (cid, "s", "t", 9, 7, "t")),
        ("INSERT INTO url_checks (client_id,url,risk,score,created_at) VALUES (?,?,?,?,?)", (9999, "u", "Low", 5, "t")),  # no such client
    ]
    for sql, params in bad:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, params)


def test_lessons_complete_undo_and_no_duplicate_activity(conn):
    cid = make_client(conn)
    repo.set_lesson(conn, cid, "malware", True)
    repo.set_lesson(conn, cid, "malware", True)
    assert repo.list_completed_lessons(conn, cid) == ["malware"]
    assert len([a for a in repo.list_activity(conn, cid, 10) if "lesson" in a["text"]]) == 1
    repo.set_lesson(conn, cid, "malware", False)
    assert repo.list_completed_lessons(conn, cid) == []


def test_dashboard_numbers_come_from_real_rows(conn):
    cid = make_client(conn)
    empty = repo.dashboard_summary(conn, cid)
    assert empty["completed_checks"] == 0 and empty["average_quiz_percent"] is None
    assert empty["lessons_total"] == len(LESSON_IDS) and empty["recent_activity"] == []

    repo.record_url_check(conn, cid, "https://a.example/", "Low", 0)
    repo.record_file_check(conn, cid, "f", 1, HASH, "Hashed")
    repo.record_password_check(conn, cid, 80, "Strong")
    repo.record_quiz_result(conn, cid, "general", "T", 7, 7)
    repo.record_quiz_result(conn, cid, "phishing", "P", 3, 6)
    repo.set_lesson(conn, cid, "malware", True)
    d = repo.dashboard_summary(conn, cid)
    assert d["completed_checks"] == 3 and d["url_checks"] == 1 and d["file_checks"] == 1
    assert d["quizzes_taken"] == 2 and d["average_quiz_percent"] == 75
    assert d["lessons_completed"] == 1 and len(d["recent_activity"]) == 6


def test_delete_removes_everything_for_that_client_only(conn):
    a, b = make_client(conn, "a"), make_client(conn, "b")
    for c in (a, b):
        repo.record_url_check(conn, c, "https://e.example/", "Low", 0)
        repo.record_file_check(conn, c, "f", 1, HASH, "Hashed")
        repo.record_password_check(conn, c, 10, "Weak")
        repo.record_quiz_result(conn, c, "general", "T", 1, 7)
        repo.set_lesson(conn, c, "malware", True)
    repo.delete_client_data(conn, a)
    for table in ("url_checks", "file_checks", "password_checks", "quiz_results", "lesson_progress", "activity"):
        assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE client_id = ?", (a,)).fetchone()[0] == 0  # noqa: S608
        assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE client_id = ?", (b,)).fetchone()[0] >= 1  # noqa: S608


def test_prune_refuses_unknown_table_names(conn):
    with pytest.raises(ValueError):
        repo._prune(conn, "clients; DROP TABLE clients", 1)
