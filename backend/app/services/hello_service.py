class HelloService:
    """Provides greeting messages for the initial endpoints."""

    GREETING_MESSAGE: str = "Hello World Patient Management System Frontend"
    ANISH_GREETING_MESSAGE: str = "Hello Anish"
    ANISH_MIYA_MESSAGE: str = "Anish Miya"

    def get_greeting(self) -> str:
        return self.GREETING_MESSAGE

    def get_anish_greeting(self) -> str:
        return self.ANISH_GREETING_MESSAGE

    def get_anish_miya_greeting(self) -> str:
        return self.ANISH_MIYA_MESSAGE
