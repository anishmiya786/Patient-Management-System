import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.config import AppConfig


@pytest.fixture()
def app() -> Flask:
    test_config = AppConfig.from_env(testing=True)
    return create_app(config=test_config)


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    return app.test_client()
