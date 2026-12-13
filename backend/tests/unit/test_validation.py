from datetime import datetime

import pytest

from app.exceptions import ValidationError
from app.models import BloodGroup
from app.services.validation import parse_iso8601_to_naive_utc, validate_patient_payload


def test_parse_iso8601_naive_treated_as_utc() -> None:
    dt = parse_iso8601_to_naive_utc("2026-11-10T09:30:00")
    assert dt == datetime(2026, 11, 10, 9, 30, 0)
    assert dt.tzinfo is None


def test_parse_iso8601_z_and_offset_normalized_to_naive_utc() -> None:
    dt_z = parse_iso8601_to_naive_utc("2026-11-10T09:30:00Z")
    dt_offset = parse_iso8601_to_naive_utc("2026-11-10T15:15:00+05:45")
    assert dt_z == datetime(2026, 11, 10, 9, 30, 0)
    assert dt_offset == datetime(2026, 11, 10, 9, 30, 0)
    assert dt_z.tzinfo is None
    assert dt_offset.tzinfo is None


@pytest.mark.parametrize("bad_value", ["", "   ", "not-a-date", "2026-99-99T00:00:00", 12345, None])
def test_parse_iso8601_rejects_invalid_values(bad_value: object) -> None:
    with pytest.raises(ValueError):
        parse_iso8601_to_naive_utc(bad_value)


def test_validate_patient_payload_valid_full_input() -> None:
    result = validate_patient_payload(
        {
            "name": "Jane Doe",
            "age": 42,
            "notes": "Urgent follow-up",
            "check_datetime": "2025-11-10T09:30:00",
            "blood_group": "AB+",
        },
        reject_id=True,
    )
    assert result.name == "Jane Doe"
    assert result.age == 42
    assert result.notes == "Urgent follow-up"
    assert result.check_datetime == datetime(2025, 11, 10, 9, 30, 0)
    assert result.blood_group == BloodGroup.AB_POS


def test_validate_patient_payload_allows_business_rule_violating_types() -> None:
    result = validate_patient_payload(
        {
            "name": "",
            "age": 150,
            "check_datetime": "2099-01-01T00:00:00",
        },
        reject_id=True,
    )
    assert result.name == ""
    assert result.age == 150
    assert result.notes is None
    assert result.blood_group is None


def test_validate_patient_payload_rejects_boolean_age() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_patient_payload(
            {
                "name": "Jane Doe",
                "age": True,
                "check_datetime": "2025-11-10T09:30:00",
            },
            reject_id=True,
        )
    assert exc_info.value.errors is not None
    assert "age" in exc_info.value.errors


def test_validate_patient_payload_rejects_id_when_requested() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_patient_payload(
            {
                "id": 99,
                "name": "Jane Doe",
                "age": 42,
                "check_datetime": "2025-11-10T09:30:00",
            },
            reject_id=True,
        )
    assert exc_info.value.errors is not None
    assert "id" in exc_info.value.errors
