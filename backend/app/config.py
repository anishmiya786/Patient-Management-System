import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_URL = "sqlite:///instance/patients.db"
VERCEL_SQLITE_URL = "sqlite:////tmp/patients.db"
DEFAULT_CORS_ORIGINS = ["http://localhost:4200", "http://127.0.0.1:4200"]
DEFAULT_MAX_CONTENT_MB = 1


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_positive_int(value: str | None, default: int) -> int:
    if not value:
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default


def _parse_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return list(default)
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items if items else list(default)


def resolve_database_url(raw_url: str) -> str:
    """Resolve relative SQLite file paths against backend/ and ensure parent directory exists."""
    if raw_url == "sqlite:///:memory:" or not raw_url.startswith("sqlite:///"):
        return raw_url

    sqlite_path = raw_url.removeprefix("sqlite:///")
    path = Path(sqlite_path)
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()

    path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{path}"


@dataclass(frozen=True)
class AppConfig:
    """Environment-driven application configuration (zero hardcoded secrets)."""

    app_env: str
    debug: bool
    testing: bool
    database_url: str
    cors_origins: list[str]
    log_level: str
    max_content_length_bytes: int

    @classmethod
    def from_env(
        cls,
        *,
        testing: bool = False,
        database_url: str | None = None,
    ) -> "AppConfig":
        if database_url is not None:
            resolved_db_url = resolve_database_url(database_url)
        elif testing:
            resolved_db_url = "sqlite:///:memory:"
        else:
            default_url = (
                VERCEL_SQLITE_URL
                if os.getenv("VERCEL") == "1"
                else DEFAULT_SQLITE_URL
            )
            resolved_db_url = resolve_database_url(
                os.getenv("DATABASE_URL", default_url)
            )

        app_env = "testing" if testing else os.getenv("APP_ENV", "development").strip().lower()
        is_production = app_env == "production"
        debug = False if (testing or is_production) else _parse_bool(os.getenv("APP_DEBUG"), False)
        max_mb = _parse_positive_int(os.getenv("MAX_CONTENT_LENGTH_MB"), DEFAULT_MAX_CONTENT_MB)

        return cls(
            app_env=app_env,
            debug=debug,
            testing=testing,
            database_url=resolved_db_url,
            cors_origins=_parse_csv(os.getenv("CORS_ORIGINS"), DEFAULT_CORS_ORIGINS),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            max_content_length_bytes=max_mb * 1024 * 1024,
        )
