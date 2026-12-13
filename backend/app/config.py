import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_URL = "sqlite:///instance/patients.db"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items if items else default


def resolve_database_url(raw_url: str) -> str:
    """Resolve relative SQLite file paths against the backend directory and ensure parent dir exists."""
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
    """Environment-driven application configuration."""

    app_env: str
    debug: bool
    testing: bool
    database_url: str
    cors_origins: list[str]
    log_level: str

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
            resolved_db_url = resolve_database_url(
                os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL)
            )

        return cls(
            app_env="testing" if testing else os.getenv("APP_ENV", "development"),
            debug=False if testing else _parse_bool(os.getenv("APP_DEBUG"), default=False),
            testing=testing,
            database_url=resolved_db_url,
            cors_origins=_parse_csv(
                os.getenv("CORS_ORIGINS"),
                default=["http://localhost:4200"],
            ),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
