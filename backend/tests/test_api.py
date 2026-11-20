"""End-to-end API tests using FastAPI's TestClient.

They need `pip install -r requirements-dev.txt` (fastapi + httpx). If those packages are
missing, the whole file is skipped, so a skip does NOT mean the endpoints passed.
"""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

TOKEN = "Kx9_fQ2mZp7LwR4tVb8Yc3NdHs6JgA1e-UoT5iXq"
OTHER = "Qe4-Zr8LmT2vYb7NxK1pWc6HdG3sJf9AuO5iVtRq"
AUTH = {"X-Client-Token": TOKEN}
H = "ab" * 32


def make_client(tmp_path, **overrides):
    settings = Settings(database_path=str(tmp_path / "api.db"), rate_limit_requests=1000, **overrides)
    return TestClient(create_app(settings), raise_server_exceptions=False)


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


# ---- health, docs, headers -----------------------------------------------------------

def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert r.headers["x-content-type-options"] == "nosniff"


def test_docs_available_in_development_and_hidden_when_disabled(tmp_path):
    assert make_client(tmp_path).get("/docs").status_code == 200
    assert make_client(tmp_path, docs_enabled=False).get("/docs").status_code == 404
    assert make_client(tmp_path, docs_enabled=False).get("/openapi.json").status_code == 404


def test_openapi_lists_the_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for p in ("/api/v1/url/analyze", "/api/v1/url/history", "/api/v1/files/checks", "/api/v1/dashboard",
              "/api/v1/quiz/results", "/api/v1/progress", "/api/v1/data", "/api/v1/password-checks"):
        assert p in paths


def test_unknown_route_is_404_json(client):
    r = client.get("/nope")
    assert r.status_code == 404 and "detail" in r.json()


def test_cors_allows_only_listed_origin(tmp_path):
    c = make_client(tmp_path, cors_origins=("http://localhost:5173",))
    ok = c.options("/api/v1/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = c.options("/api/v1/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


# ---- URL analysis --------------------------------------------------------------------

def test_analyze_url_without_token_works_but_is_not_saved(client):
    r = client.post("/api/v1/url/analyze", json={"url": "http://192.168.1.1/login"})
    assert r.status_code == 200
    body = r.json()
    assert body["risk"] == "High" and body["saved"] is False and body["checks"] and body["reasons"]
    assert body["display_url"] == "http://192.168.1.1/login"


def test_analyze_url_with_token_is_saved_without_secrets(client):
    r = client.post("/api/v1/url/analyze", headers=AUTH, json={"url": "https://u:pw@example.com/a?token=SECRET#x"})
    assert r.status_code == 200 and r.json()["saved"] is True
    hist = client.get("/api/v1/url/history", headers=AUTH).json()
    assert hist[0]["url"] == "https://example.com/a"
    assert "SECRET" not in str(hist) and "pw" not in hist[0]["url"]


@pytest.mark.parametrize("bad", ["", "example.com", "javascript:alert(1)", "ftp://x.example", "http://a b.com"])
def test_analyze_invalid_url_is_422_with_string_message(client, bad):
    r = client.post("/api/v1/url/analyze", json={"url": bad})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_analyze_rejects_bad_bodies(client):
    assert client.post("/api/v1/url/analyze", json={}).status_code == 422
    assert client.post("/api/v1/url/analyze", json={"url": "https://a.example", "x": 1}).status_code == 422
    assert client.post("/api/v1/url/analyze", json={"url": "x" * 2049}).status_code == 422
    assert client.post("/api/v1/url/analyze", content=b"not json", headers={"content-type": "application/json"}).status_code == 422
    assert client.post("/api/v1/url/analyze", json={"url": "https://a.example"}, headers={"X-Client-Token": "bad"}).status_code == 401


def test_history_requires_token_and_respects_limit(client):
    assert client.get("/api/v1/url/history").status_code == 401
    for i in range(3):
        client.post("/api/v1/url/analyze", headers=AUTH, json={"url": f"https://e{i}.example"})
    assert len(client.get("/api/v1/url/history?limit=2", headers=AUTH).json()) == 2
    assert client.get("/api/v1/url/history?limit=0", headers=AUTH).status_code == 422
    assert client.get("/api/v1/url/history?limit=101", headers=AUTH).status_code == 422


# ---- other history endpoints ---------------------------------------------------------

def test_file_checks(client):
    ok = client.post("/api/v1/files/checks", headers=AUTH, json={"name": "a/b/report.pdf", "size": 5, "sha256": H.upper(), "result": "Hashed"})
    assert ok.status_code == 201
    row = client.get("/api/v1/files/checks", headers=AUTH).json()[0]
    assert row["name"] == "report.pdf" and row["sha256"] == H
    for bad in ({"sha256": "zz"}, {"result": "Nope"}, {"size": -5}, {"content": "bytes"}):
        body = {"name": "a", "size": 1, "sha256": H, "result": "Hashed", **bad}
        assert client.post("/api/v1/files/checks", headers=AUTH, json=body).status_code == 422


def test_password_check_stores_score_only(client):
    assert client.post("/api/v1/password-checks", headers=AUTH, json={"score": 80, "label": "Strong"}).status_code == 201
    assert client.post("/api/v1/password-checks", headers=AUTH, json={"score": 80, "label": "Strong", "password": "x"}).status_code == 422
    assert client.get("/api/v1/password-checks", headers=AUTH).json()[0]["score"] == 80


def test_quiz_results_use_server_titles_and_validate(client):
    assert client.post("/api/v1/quiz/results", headers=AUTH, json={"set_id": "general", "score": 5, "total": 7}).status_code == 201
    assert client.get("/api/v1/quiz/results", headers=AUTH).json()[0]["set_title"] == "Cybersecurity Basics Quiz"
    for bad in ({"set_id": "x", "score": 1, "total": 7}, {"set_id": "general", "score": 9, "total": 7},
                {"set_id": "general", "score": 1, "total": 3}):
        assert client.post("/api/v1/quiz/results", headers=AUTH, json=bad).status_code == 422


def test_lesson_progress(client):
    assert client.get("/api/v1/progress", headers=AUTH).json() == {"completed": [], "total": 11}
    r = client.put("/api/v1/progress/lessons/malware", headers=AUTH, json={"completed": True})
    assert r.status_code == 200 and r.json()["completed"] == ["malware"]
    assert client.put("/api/v1/progress/lessons/nope", headers=AUTH, json={"completed": True}).status_code == 404
    assert client.put("/api/v1/progress/lessons/malware", headers=AUTH, json={"completed": "maybe"}).status_code == 422
    assert client.put("/api/v1/progress/lessons/malware", headers=AUTH, json={"completed": False}).json()["completed"] == []


# ---- identity, isolation, dashboard, delete ------------------------------------------

def test_weak_guessable_token_is_refused(client):
    assert client.get("/api/v1/dashboard", headers={"X-Client-Token": "a" * 40}).status_code == 401


def test_production_adds_hsts_and_development_does_not(tmp_path):
    assert "strict-transport-security" not in make_client(tmp_path).get("/api/v1/health").headers
    prod = make_client(tmp_path, env="production", cors_origins=("https://app.example",), docs_enabled=False)
    assert "max-age" in prod.get("/api/v1/health").headers["strict-transport-security"]


@pytest.mark.parametrize("path", ["/api/v1/dashboard", "/api/v1/progress", "/api/v1/files/checks",
                                  "/api/v1/quiz/results", "/api/v1/password-checks", "/api/v1/url/history"])
def test_protected_routes_need_a_valid_token(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-Client-Token": "short"}).status_code == 401
    assert client.get(path, headers={"X-Client-Token": "!" * 40}).status_code == 401


def test_clients_are_isolated(client):
    client.post("/api/v1/files/checks", headers=AUTH, json={"name": "a", "size": 1, "sha256": H, "result": "Hashed"})
    assert client.get("/api/v1/files/checks", headers={"X-Client-Token": OTHER}).json() == []


def test_dashboard_is_empty_then_reflects_real_activity(client):
    d = client.get("/api/v1/dashboard", headers=AUTH).json()
    assert d["completed_checks"] == 0 and d["average_quiz_percent"] is None and d["recent_activity"] == []
    client.post("/api/v1/url/analyze", headers=AUTH, json={"url": "https://a.example"})
    client.post("/api/v1/quiz/results", headers=AUTH, json={"set_id": "phishing", "score": 3, "total": 6})
    d = client.get("/api/v1/dashboard", headers=AUTH).json()
    assert d["url_checks"] == 1 and d["quizzes_taken"] == 1 and d["average_quiz_percent"] == 50
    assert len(d["recent_activity"]) == 2


def test_delete_data(client):
    client.post("/api/v1/files/checks", headers=AUTH, json={"name": "a", "size": 1, "sha256": H, "result": "Hashed"})
    assert client.delete("/api/v1/data", headers=AUTH).status_code == 204
    assert client.get("/api/v1/files/checks", headers=AUTH).json() == []
    assert client.delete("/api/v1/data").status_code == 401


# ---- limits and errors ---------------------------------------------------------------

def test_client_capacity_limit_returns_503(tmp_path):
    c = make_client(tmp_path, max_clients=1)
    assert c.get("/api/v1/dashboard", headers=AUTH).status_code == 200
    assert c.get("/api/v1/dashboard", headers={"X-Client-Token": OTHER}).status_code == 503
    assert c.get("/api/v1/dashboard", headers=AUTH).status_code == 200


def test_rate_limit_and_body_size(tmp_path):
    c = TestClient(create_app(Settings(database_path=str(tmp_path / "r.db"), rate_limit_requests=3, max_body_bytes=300)))
    big = c.post("/api/v1/url/analyze", json={"url": "https://a.example/" + "x" * 400})
    assert big.status_code == 413
    codes = [c.post("/api/v1/url/analyze", json={"url": "https://a.example"}).status_code for _ in range(4)]
    assert 429 in codes and codes[0] == 200
    assert c.get("/api/v1/health").status_code == 200  # health is exempt


def test_unexpected_errors_are_generic_and_leak_nothing(tmp_path, monkeypatch):
    c = make_client(tmp_path)

    def explode(*a, **k):
        raise RuntimeError("secret internal detail /srv/app/db.sqlite")

    monkeypatch.setattr("app.routers.urls.analyze_url", explode)
    r = c.post("/api/v1/url/analyze", json={"url": "https://a.example"})
    assert r.status_code == 500 and r.json() == {"detail": "Internal server error."}
    assert "secret" not in r.text


def test_sql_injection_attempts_are_harmless(client):
    client.post("/api/v1/files/checks", headers=AUTH, json={"name": "x'); DROP TABLE clients;--", "size": 1, "sha256": H, "result": "Hashed"})
    assert client.get("/api/v1/files/checks", headers=AUTH).json()[0]["name"].startswith("x')")
    assert client.get("/api/v1/dashboard", headers={"X-Client-Token": "' OR '1'='1" + "a" * 30}).status_code == 401


def test_access_log_has_no_tokens_or_query_strings(client, caplog):
    import logging

    with caplog.at_level(logging.INFO, logger="cyberguard.access"):
        client.get("/api/v1/url/history?limit=5", headers=AUTH)
    text = caplog.text
    assert "/api/v1/url/history" in text and TOKEN not in text and "limit=5" not in text
