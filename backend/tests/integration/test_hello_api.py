from flask.testing import FlaskClient


def test_get_hello_returns_expected_greeting(client: FlaskClient) -> None:
    response = client.get("/hello")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {
        "message": "Hello World Patient Management System Frontend",
    }


def test_get_hello_one_returns_hello_anish(client: FlaskClient) -> None:
    response = client.get("/hello-one")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"message": "Hello Anish"}


def test_get_hello_two_returns_anish_miya(client: FlaskClient) -> None:
    response = client.get("/hello-two")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == "Anish Miya"


def test_get_hello_allows_configured_cors_origin(client: FlaskClient) -> None:
    response = client.get("/hello", headers={"Origin": "http://localhost:4200"})

    assert response.status_code == 200
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:4200"


def test_get_hello_blocks_unconfigured_cors_origin(client: FlaskClient) -> None:
    response = client.get("/hello", headers={"Origin": "https://evil.example.com"})

    assert response.status_code == 200
    assert response.headers.get("Access-Control-Allow-Origin") is None


def test_swagger_spec_documents_hello_endpoint(client: FlaskClient) -> None:
    response = client.get("/swagger.json")

    assert response.status_code == 200
    spec = response.get_json()
    assert spec is not None
    assert "/hello" in spec["paths"]
    assert "/hello-one" in spec["paths"]
    assert "/hello-two" in spec["paths"]


def test_unknown_route_returns_json_404(client: FlaskClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.is_json
    payload = response.get_json()
    assert payload is not None
    assert "message" in payload


def test_disallowed_method_on_hello_returns_json_405(client: FlaskClient) -> None:
    response = client.post("/hello")

    assert response.status_code == 405
    assert response.is_json
    payload = response.get_json()
    assert payload is not None
    assert "message" in payload
