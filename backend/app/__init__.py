import logging
import os
from typing import Any

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request
from flask_cors import CORS
from flask_restx import Api
from sqlalchemy import inspect as sa_inspect
from werkzeug.exceptions import HTTPException

import app.models  # noqa: F401 — ensure ORM models are registered on metadata
from app.config import BACKEND_DIR, AppConfig
from app.exceptions import NotFoundError, ValidationError
from app.extensions import db
from app.logging_config import configure_logging
from app.resources.patient_resource import patients_ns

logger = logging.getLogger(__name__)


def _validation_error_payload(exc: ValidationError) -> dict[str, Any]:
    payload: dict[str, Any] = {"message": exc.message}
    if exc.errors:
        payload["errors"] = exc.errors
    return payload


def _register_security_headers(app: Flask) -> None:
    """Apply baseline HTTP security headers on every response."""

    @app.after_request
    def add_security_headers(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.path.startswith("/patients"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


def _register_error_handlers(app: Flask, api: Api) -> None:
    """Register centralized JSON exception handlers for Flask and Flask-RESTX."""

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError) -> tuple[Response, int]:
        return jsonify(_validation_error_payload(exc)), exc.status_code

    @app.errorhandler(NotFoundError)
    def handle_not_found_error(exc: NotFoundError) -> tuple[Response, int]:
        return jsonify({"message": exc.message}), exc.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException) -> tuple[Response, int]:
        status_code = exc.code if exc.code is not None else 500
        message = exc.description if exc.description else "HTTP error"
        return jsonify({"message": message}), status_code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled application error: %s", type(exc).__name__)
        return jsonify({"message": "Internal server error"}), 500

    @api.errorhandler(ValidationError)
    def handle_api_validation_error(exc: ValidationError) -> tuple[dict[str, Any], int]:
        return _validation_error_payload(exc), exc.status_code

    @api.errorhandler(NotFoundError)
    def handle_api_not_found_error(exc: NotFoundError) -> tuple[dict[str, str], int]:
        return {"message": exc.message}, exc.status_code

    @api.errorhandler(HTTPException)
    def handle_api_http_exception(exc: HTTPException) -> tuple[dict[str, Any], int]:
        status_code = exc.code if exc.code is not None else 500
        message = exc.description if exc.description else "HTTP error"
        return {"message": message}, status_code

    @api.errorhandler(Exception)
    def handle_api_unexpected_exception(exc: Exception) -> tuple[dict[str, str], int]:
        logger.exception("Unhandled API error: %s", type(exc).__name__)
        return {"message": "Internal server error"}, 500


def _ensure_serverless_migrations(app: Flask, database_url: str) -> None:
    """Run Alembic migrations automatically on Vercel cold start for ephemeral /tmp SQLite."""
    with app.app_context():
        if sa_inspect(db.engine).has_table("patients"):
            return

        alembic_cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
        alembic_cfg.set_main_option("sqlalchemy.url", database_url)
        alembic_command.upgrade(alembic_cfg, "head")
        logger.info("Applied Alembic migrations for serverless environment")


def create_app(config: AppConfig | None = None) -> Flask:
    """Application factory for the Patient Management System backend."""
    load_dotenv(BACKEND_DIR / ".env")
    app_config = config if config is not None else AppConfig.from_env()

    configure_logging(app_config.log_level)

    app = Flask(__name__)
    app.config["DEBUG"] = app_config.debug
    app.config["TESTING"] = app_config.testing
    app.config["SQLALCHEMY_DATABASE_URI"] = app_config.database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = app_config.max_content_length_bytes
    app.config["RESTX_MASK_SWAGGER"] = False
    app.config["RESTX_ERROR_404_HELP"] = False

    db.init_app(app)

    CORS(
        app,
        resources={
            r"/*": {
                "origins": app_config.cors_origins,
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
                "max_age": 600,
            }
        },
    )

    @app.get("/")
    def root_index() -> tuple[Response, int]:
        return (
            jsonify(
                {
                    "service": "Patient Management System API",
                    "docs": "/docs",
                    "patients": "/patients",
                }
            ),
            200,
        )

    api = Api(
        app,
        title="Patient Management System API",
        version="1.0.0",
        description="Flask-RESTX REST API for the Patient Management System.",
        doc="/docs",
    )

    api.add_namespace(patients_ns, path="/patients")

    _register_security_headers(app)
    _register_error_handlers(app, api)

    if os.getenv("VERCEL") == "1" and not app_config.testing:
        _ensure_serverless_migrations(app, app_config.database_url)

    logger.info("Backend application initialized (env=%s)", app_config.app_env)
    return app
