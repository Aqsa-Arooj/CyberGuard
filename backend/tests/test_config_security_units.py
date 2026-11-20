import pytest

from app.config import ConfigError, load_settings
from app.ratelimit import SlidingWindowLimiter
from app.tokens import hash_token, is_valid_token


# ---- config --------------------------------------------------------------------------

def test_defaults_are_safe_for_development():
    s = load_settings({})
    assert s.env == "development" and s.docs_enabled is True
    assert "*" not in s.cors_origins and s.rate_limit_requests == 60 and s.max_body_bytes == 16384


def test_production_turns_docs_off_by_default_and_can_enable_them():
    assert load_settings({"CYBERGUARD_ENV": "production", "CORS_ORIGINS": "https://app.example"}).docs_enabled is False
    on = load_settings({"CYBERGUARD_ENV": "production", "CORS_ORIGINS": "https://app.example", "DOCS_ENABLED": "true"})
    assert on.docs_enabled is True


@pytest.mark.parametrize("env", [
    {"CORS_ORIGINS": "*"},
    {"CORS_ORIGINS": "https://a.example,*"},
    {"CORS_ORIGINS": "app.example"},
    {"CYBERGUARD_ENV": "production", "CORS_ORIGINS": "http://app.example"},
    {"CYBERGUARD_ENV": "staging"},
    {"RATE_LIMIT_REQUESTS": "abc"},
    {"RATE_LIMIT_REQUESTS": "0"},
    {"MAX_BODY_BYTES": "99999999999"},
    {"DOCS_ENABLED": "maybe"},
    {"LOG_LEVEL": "LOUD"},
])
def test_unsafe_or_invalid_settings_are_refused(env):
    with pytest.raises(ConfigError):
        load_settings(env)


def test_values_are_read_and_origins_are_cleaned():
    s = load_settings({"CORS_ORIGINS": "http://localhost:3000/ , https://x.example", "RATE_LIMIT_REQUESTS": "5",
                       "DATABASE_PATH": "data/x.db"})
    assert s.cors_origins == ("http://localhost:3000", "https://x.example")
    assert s.rate_limit_requests == 5 and s.database_path == "data/x.db"


# ---- rate limiter --------------------------------------------------------------------

class Clock:
    t = 1000.0

    def __call__(self):
        return self.t


def test_limiter_blocks_after_limit_and_reports_retry_after():
    clock = Clock()
    lim = SlidingWindowLimiter(3, 60, clock)
    assert [lim.check("ip")[0] for _ in range(3)] == [True, True, True]
    allowed, retry = lim.check("ip")
    assert allowed is False and 1 <= retry <= 60


def test_limiter_recovers_after_window_and_keys_are_independent():
    clock = Clock()
    lim = SlidingWindowLimiter(2, 10, clock)
    lim.check("a"), lim.check("a")
    assert lim.check("a")[0] is False
    assert lim.check("b")[0] is True
    clock.t += 10.1
    assert lim.check("a")[0] is True


def test_limiter_cleanup_frees_idle_keys():
    clock = Clock()
    lim = SlidingWindowLimiter(5, 10, clock)
    for i in range(50):
        lim.check(f"ip{i}")
    clock.t += 100
    for _ in range(500):
        lim.check("busy")
    assert len(lim._hits) < 10


# ---- tokens --------------------------------------------------------------------------

GOOD = "Kx9_fQ2mZp7LwR4tVb8Yc3NdHs6JgA1e-UoT5iXq"


@pytest.mark.parametrize("token", [GOOD, GOOD[:32], GOOD + GOOD[:20]])
def test_valid_tokens(token):
    assert is_valid_token(token)


@pytest.mark.parametrize("token", ["", "short", "a" * 31, "a" * 129, "a" * 31 + " ", "a" * 31 + "!",
                                   "a" * 31 + "\n", "é" * 40, None, 123,
                                   "a" * 40, "ab" * 30, "1234567890" * 4])  # long but guessable
def test_invalid_tokens(token):
    assert not is_valid_token(token)


def test_token_hash_is_stable_and_does_not_contain_the_token():
    t = "t" * 40
    assert hash_token(t) == hash_token(t) and len(hash_token(t)) == 64 and t not in hash_token(t)
    assert hash_token(t) != hash_token("u" * 40)
