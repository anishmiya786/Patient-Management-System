from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.exceptions import ValidationError
from app.models.patient import BloodGroup

ALLOWED_BLOOD_GROUPS: frozenset[str] = frozenset(member.value for member in BloodGroup)
MAX_NAME_LENGTH = 255
MAX_NOTES_LENGTH = 10_000
DEFAULT_PER_PAGE = 5
MAX_PER_PAGE = 100


@dataclass(frozen=True)
class ValidatedPatientInput:
    """Validated input fields ready for Patient creation or full replacement."""

    name: str
    age: int
    notes: str | None
    check_datetime: datetime
    blood_group: BloodGroup | None


def parse_iso8601_to_naive_utc(raw_value: Any) -> datetime:
    """Parse an ISO 8601 datetime string and normalize it to naive UTC (REQ-BE-011)."""
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError("Must be a valid ISO 8601 datetime string.")

    try:
        parsed = datetime.fromisoformat(raw_value.strip())
    except ValueError as exc:
        raise ValueError("Must be a valid ISO 8601 datetime string.") from exc

    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def validate_patient_payload(
    payload: Any,
    *,
    reject_id: bool,
) -> ValidatedPatientInput:
    """Validate incoming patient JSON payload (REQ-BE-008 through REQ-BE-014).

    Distinguishes input validation (HTTP 400) from business status rules (stored as Failed):
    - Missing required fields, wrong data types, or length overflows raise ValidationError (400).
    - Valid types that break status rules (e.g. age=150, name="", future check_datetime)
      pass validation and are evaluated by evaluate_patient_status().
    """
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    errors: dict[str, str] = {}

    if reject_id and "id" in payload:
        errors["id"] = "Client-supplied 'id' is not allowed when creating a patient."

    # name (required string; empty string "" is valid input and handled by status rule 2)
    name_val: str | None = None
    if "name" not in payload or payload["name"] is None:
        errors["name"] = "Field 'name' is required."
    elif not isinstance(payload["name"], str):
        errors["name"] = "Field 'name' must be a string."
    elif len(payload["name"]) > MAX_NAME_LENGTH:
        errors["name"] = f"Field 'name' must be at most {MAX_NAME_LENGTH} characters."
    else:
        name_val = payload["name"]

    # age (required integer; booleans are rejected even though bool subclasses int)
    age_val: int | None = None
    if "age" not in payload or payload["age"] is None:
        errors["age"] = "Field 'age' is required."
    elif isinstance(payload["age"], bool) or not isinstance(payload["age"], int):
        errors["age"] = "Field 'age' must be an integer."
    else:
        age_val = payload["age"]

    # check_datetime (required ISO 8601 datetime string -> naive UTC)
    check_dt_val: datetime | None = None
    if "check_datetime" not in payload or payload["check_datetime"] is None:
        errors["check_datetime"] = "Field 'check_datetime' is required."
    else:
        try:
            check_dt_val = parse_iso8601_to_naive_utc(payload["check_datetime"])
        except ValueError as exc:
            errors["check_datetime"] = str(exc)

    # notes (optional string or null)
    notes_val: str | None = None
    if "notes" in payload and payload["notes"] is not None:
        if not isinstance(payload["notes"], str):
            errors["notes"] = "Field 'notes' must be a string or null."
        elif len(payload["notes"]) > MAX_NOTES_LENGTH:
            errors["notes"] = f"Field 'notes' must be at most {MAX_NOTES_LENGTH} characters."
        else:
            notes_val = payload["notes"]

    # blood_group (optional enum string or null)
    blood_group_val: BloodGroup | None = None
    if "blood_group" in payload and payload["blood_group"] is not None:
        raw_bg = payload["blood_group"]
        if not isinstance(raw_bg, str) or raw_bg not in ALLOWED_BLOOD_GROUPS:
            allowed_list = ", ".join(member.value for member in BloodGroup)
            errors["blood_group"] = (
                f"Field 'blood_group' must be one of: {allowed_list} (or null)."
            )
        else:
            blood_group_val = BloodGroup(raw_bg)

    if errors:
        raise ValidationError("Validation failed.", errors=errors)

    assert name_val is not None
    assert age_val is not None
    assert check_dt_val is not None

    return ValidatedPatientInput(
        name=name_val,
        age=age_val,
        notes=notes_val,
        check_datetime=check_dt_val,
        blood_group=blood_group_val,
    )


def parse_pagination_params(args: Mapping[str, str]) -> tuple[str | None, int, int]:
    """Validate optional search, page, and per_page query parameters (REQ-BONUS-003)."""
    errors: dict[str, str] = {}
    search = args.get("search")

    page = 1
    raw_page = args.get("page")
    if raw_page is not None and raw_page != "":
        try:
            page = int(raw_page)
            if page < 1:
                errors["page"] = "Query parameter 'page' must be an integer >= 1."
        except ValueError:
            errors["page"] = "Query parameter 'page' must be an integer >= 1."

    per_page = DEFAULT_PER_PAGE
    raw_per_page = args.get("per_page")
    if raw_per_page is not None and raw_per_page != "":
        try:
            per_page = int(raw_per_page)
            if per_page < 1 or per_page > MAX_PER_PAGE:
                errors["per_page"] = (
                    f"Query parameter 'per_page' must be an integer between 1 and {MAX_PER_PAGE}."
                )
        except ValueError:
            errors["per_page"] = (
                f"Query parameter 'per_page' must be an integer between 1 and {MAX_PER_PAGE}."
            )

    if errors:
        raise ValidationError("Invalid query parameters.", errors=errors)

    return search, page, per_page
