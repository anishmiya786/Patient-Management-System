import logging
from typing import Any

from dotenv import load_dotenv
from flask import Flask, Response, jsonify
from flask_cors import CORS
from flask_restx import Api
from werkzeug.exceptions import HTTPException

from app.config import AppConfig
from app.logging_config import configure_logging
from app.resources.hello_resource import hello_ns, hello_one_ns, hello_two_ns

logger = logging.getLogger(__name__)


def _register_error_handlers(app: Flask, api: Api) -> None:
    """Register centralized JSON exception handlers for Flask and Flask-RESTX."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException) -> tuple[Response, int]:
        status_code = exc.code if exc.code is not None else 500
        message = exc.description if exc.description else "HTTP error"
        return jsonify({"message": message}), status_code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled application error: %s", type(exc).__name__)
        return jsonify({"message": "Internal server error"}), 500

    @api.errorhandler(HTTPException)
    def handle_api_http_exception(exc: HTTPException) -> tuple[dict[str, Any], int]:
        status_code = exc.code if exc.code is not None else 500
        message = exc.description if exc.description else "HTTP error"
        return {"message": message}, status_code

    @api.errorhandler(Exception)
    def handle_api_unexpected_exception(exc: Exception) -> tuple[dict[str, str], int]:
        logger.exception("Unhandled API error: %s", type(exc).__name__)
        return {"message": "Internal server error"}, 500


def create_app(config: AppConfig | None = None) -> Flask:
    """Application factory for the Patient Management System backend."""
    load_dotenv()
    app_config = config if config is not None else AppConfig.from_env()

    configure_logging(app_config.log_level)

    app = Flask(__name__)
    app.config["DEBUG"] = app_config.debug
    app.config["TESTING"] = app_config.testing
    app.config["RESTX_MASK_SWAGGER"] = False

    CORS(app, resources={r"/*": {"origins": app_config.cors_origins}})

    api = Api(
        app,
        title="Patient Management System API",
        version="0.1.0",
        description="Flask-RESTX REST API for the Patient Management System.",
        doc="/docs",
    )

    api.add_namespace(hello_ns, path="/hello")
    api.add_namespace(hello_one_ns, path="/hello-one")
    api.add_namespace(hello_two_ns, path="/hello-two")

    _register_error_handlers(app, api)

    logger.info("Backend application initialized (env=%s)", app_config.app_env)
    return app
