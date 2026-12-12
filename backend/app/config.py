import os
from dataclasses import dataclass


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items if items else default


@dataclass(frozen=True)
class AppConfig:
    """Environment-driven application configuration."""

    app_env: str
    debug: bool
    testing: bool
    cors_origins: list[str]
    log_level: str

    @classmethod
    def from_env(cls, *, testing: bool = False) -> "AppConfig":
        return cls(
            app_env="testing" if testing else os.getenv("APP_ENV", "development"),
            debug=False if testing else _parse_bool(os.getenv("APP_DEBUG"), default=False),
            testing=testing,
            cors_origins=_parse_csv(
                os.getenv("CORS_ORIGINS"),
                default=["http://localhost:4200"],
            ),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
