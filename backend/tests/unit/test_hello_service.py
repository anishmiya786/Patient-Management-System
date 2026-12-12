from app.services.hello_service import HelloService


def test_get_greeting_returns_expected_message() -> None:
    service = HelloService()
    assert service.get_greeting() == "Hello World Patient Management System Frontend"


def test_get_anish_greeting_returns_expected_message() -> None:
    service = HelloService()
    assert service.get_anish_greeting() == "Hello Anish"


def test_get_anish_miya_greeting_returns_expected_message() -> None:
    service = HelloService()
    assert service.get_anish_miya_greeting() == "Anish Miya"
