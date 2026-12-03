"""DATABASE_PATH handling, including the Vercel case (only /tmp is writable there)."""
# ruff: noqa: S108, S603

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from app.config import BACKEND_DIR, SERVERLESS_DATABASE_PATH, load_settings
from app.database import DatabaseInitError, connect, init_db


def test_local_default_is_unchanged():
    s = load_settings({})
    assert s.database_path == str(BACKEND_DIR / "data" / "cyberguard.db")
    assert load_settings({"DATABASE_PATH": "   "}).database_path == s.database_path


def test_database_path_env_is_used():
    assert load_settings({"DATABASE_PATH": "/tmp/cyberguard.db"}).database_path == "/tmp/cyberguard.db"
    assert load_settings({"DATABASE_PATH": " /tmp/x.db "}).database_path == "/tmp/x.db"


def test_on_vercel_without_database_path_the_default_is_tmp_not_the_read_only_code_folder():
    s = load_settings({"VERCEL": "1"})
    assert s.database_path == SERVERLESS_DATABASE_PATH == "/tmp/cyberguard.db"


def test_explicit_database_path_wins_over_the_vercel_default():
    assert load_settings({"VERCEL": "1", "DATABASE_PATH": "/tmp/other.db"}).database_path == "/tmp/other.db"


def test_parent_folders_are_created(tmp_path):
    path = tmp_path / "a" / "b" / "c" / "cyberguard.db"
    init_db(str(path))
    assert path.exists()
    conn = connect(str(path))
    try:
        assert conn.execute("SELECT count(*) FROM clients").fetchone()[0] == 0
    finally:
        conn.close()


def test_init_is_repeatable_and_keeps_data(tmp_path):
    path = str(tmp_path / "x" / "db.sqlite")
    init_db(path)
    c = connect(path)
    c.execute("INSERT INTO clients (token_hash, created_at) VALUES ('h', 't')")
    c.commit()
    c.close()
    init_db(path)  # a second start must not wipe or fail
    c = connect(path)
    try:
        assert c.execute("SELECT count(*) FROM clients").fetchone()[0] == 1
    finally:
        c.close()


def test_memory_database_still_works():
    init_db(":memory:")


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs a normal user to make a read-only folder")
def test_read_only_location_gives_a_clear_error(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(stat.S_IREAD | stat.S_IEXEC)
    try:
        with pytest.raises(DatabaseInitError) as e:
            init_db(str(locked / "sub" / "cyberguard.db"))
        assert "DATABASE_PATH" in str(e.value) and "/tmp/cyberguard.db" in str(e.value)
    finally:
        locked.chmod(stat.S_IRWXU)


def test_startup_database_init_works_with_tmp_path_in_a_fresh_process(tmp_path):
    """Starts a fresh Python process the way a serverless instance would: env var only, then init."""
    db = tmp_path / "tmpdir" / "cyberguard.db"
    code = (
        "from app.config import load_settings\n"
        "from app.database import init_db, connect\n"
        "s = load_settings()\n"
        "init_db(s.database_path)\n"
        "c = connect(s.database_path)\n"
        "print(s.database_path, c.execute('SELECT count(*) FROM url_checks').fetchone()[0])\n"
    )
    env = {**os.environ, "DATABASE_PATH": str(db), "CYBERGUARD_ENV": "production",
           "CORS_ORIGINS": "https://frontend.example"}
    env.pop("VERCEL", None)
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.split() == [str(db), "0"]
    assert Path(db).exists()


def test_production_without_cors_origins_explains_what_to_set():
    from app.config import ConfigError

    with pytest.raises(ConfigError, match="CORS_ORIGINS"):
        load_settings({"CYBERGUARD_ENV": "production"})
    ok = load_settings({"CYBERGUARD_ENV": "production", "CORS_ORIGINS": "https://frontend.example"})
    assert ok.cors_origins == ("https://frontend.example",)
