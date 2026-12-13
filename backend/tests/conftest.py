from collections.abc import Iterator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.config import AppConfig
from app.extensions import db


@pytest.fixture()
def app() -> Iterator[Flask]:
    test_config = AppConfig.from_env(testing=True)
    flask_app = create_app(config=test_config)
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    return app.test_client()
