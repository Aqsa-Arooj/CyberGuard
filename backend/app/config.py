"""Settings come from environment variables (optionally a local .env file).

Secrets never live in the code. This project has no required secrets today;
if an optional reputation API key is added later it must be read from here.
"""

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


# Serverless hosts (Vercel) have a read-only code directory; only /tmp is writable, and it is NOT
# persistent: it is wiped when the instance is recycled or the app is redeployed.
SERVERLESS_DATABASE_PATH = "/tmp/cyberguard.db"  # noqa: S108  (intentional: the only writable place on Vercel)


class ConfigError(ValueError):
    """Raised when a setting is missing or unsafe."""


@dataclass(frozen=True)
class Settings:
    env: str = "development"
    database_path: str = str(BACKEND_DIR / "data" / "cyberguard.db")
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    max_body_bytes: int = 16 * 1024
    max_clients: int = 10_000
    docs_enabled: bool = True
    log_level: str = "INFO"


def _int(environ, name, default, low, high):
    raw = environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a whole number.") from exc
    if not low <= value <= high:
        raise ConfigError(f"{name} must be between {low} and {high}.")
    return value


def _bool(environ, name, default):
    raw = environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in ("1", "true", "yes", "on"):
        return True
    if value in ("0", "false", "no", "off"):
        return False
    raise ConfigError(f"{name} must be true or false.")


def load_settings(environ=None) -> Settings:
    """Build Settings. Pass a dict in tests; by default the real environment is used."""
    if environ is None:
        try:
            from dotenv import load_dotenv

            load_dotenv(BACKEND_DIR / ".env")
        except ImportError:  # python-dotenv is optional
            pass
        environ = os.environ

    env = environ.get("CYBERGUARD_ENV", "development").strip().lower()
    if env not in ("development", "production"):
        raise ConfigError("CYBERGUARD_ENV must be 'development' or 'production'.")

    origins_raw = environ.get("CORS_ORIGINS")
    if origins_raw is None or origins_raw.strip() == "":
        origins = Settings.cors_origins
    else:
        origins = tuple(o.strip().rstrip("/") for o in origins_raw.split(",") if o.strip())
    if "*" in origins:
        raise ConfigError("CORS_ORIGINS must list exact origins. '*' is not allowed.")
    for origin in origins:
        if not origin.startswith(("http://", "https://")):
            raise ConfigError(f"CORS origin '{origin}' must start with http:// or https://")
    if env == "production" and not (origins_raw or "").strip():
        raise ConfigError(
            "In production, set CORS_ORIGINS to your frontend's exact https:// address "
            "(for example https://your-frontend.vercel.app). The local development defaults are not used."
        )
    if env == "production" and any(o.startswith("http://") and "localhost" not in o for o in origins):
        raise ConfigError("In production, CORS origins must use https://")

    level = environ.get("LOG_LEVEL", "INFO").strip().upper()
    if level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise ConfigError("LOG_LEVEL must be DEBUG, INFO, WARNING or ERROR.")

    database_path = (environ.get("DATABASE_PATH") or "").strip()
    if not database_path:
        # Local development keeps the default. On Vercel (which sets VERCEL) the default would be read-only.
        database_path = SERVERLESS_DATABASE_PATH if environ.get("VERCEL") else Settings.database_path

    return Settings(
        env=env,
        database_path=database_path,
        cors_origins=origins,
        rate_limit_requests=_int(environ, "RATE_LIMIT_REQUESTS", 60, 1, 10_000),
        rate_limit_window_seconds=_int(environ, "RATE_LIMIT_WINDOW_SECONDS", 60, 1, 3600),
        max_body_bytes=_int(environ, "MAX_BODY_BYTES", 16 * 1024, 256, 1_048_576),
        max_clients=_int(environ, "MAX_CLIENTS", 10_000, 1, 10_000_000),
        docs_enabled=_bool(environ, "DOCS_ENABLED", env != "production"),
        log_level=level,
    )
