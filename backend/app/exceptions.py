class AppError(Exception):
    """Base application exception with HTTP status code."""

    status_code: int = 500

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    """Raised when client input fails schema/type validation (HTTP 400)."""

    status_code: int = 400

    def __init__(
        self,
        message: str = "Validation failed",
        errors: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.errors = errors


class NotFoundError(AppError):
    """Raised when a requested resource does not exist (HTTP 404)."""

    status_code: int = 404
