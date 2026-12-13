from datetime import datetime, timezone
from typing import Protocol

from app.models.patient import PatientStatus


class PatientStatusInput(Protocol):
    """Minimal patient interface required by the status rules engine."""

    age: int
    name: str
    check_datetime: datetime
    notes: str | None


def _to_naive_utc(dt: datetime) -> datetime:
    """Normalize a datetime to naive UTC (treat naive values as UTC per REQ-BE-011)."""
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def evaluate_patient_status(
    patient: PatientStatusInput,
    *,
    now: datetime | None = None,
) -> str:
    """Evaluate patient status in strict priority order (first match wins, REQ-BE-023).

    Rules:
        1. Age < 0 or > 120 -> "Failed"
        2. Name contains digits or stripped length < 2 -> "Failed"
        3. check_datetime is in the future (UTC) -> "Failed"
        4. notes contains "urgent" (case-insensitive) -> "Checked"
        5. Default -> "Pending"
    """
    # Rule 1: Age range [0, 120]
    if patient.age < 0 or patient.age > 120:
        return PatientStatus.FAILED.value

    # Rule 2: Name must not contain digits and must have at least 2 non-whitespace chars
    if any(char.isdigit() for char in patient.name) or len(patient.name.strip()) < 2:
        return PatientStatus.FAILED.value

    # Rule 3: Check datetime must not be in the future (UTC)
    current_utc = (
        _to_naive_utc(now)
        if now is not None
        else datetime.now(timezone.utc).replace(tzinfo=None)
    )
    if _to_naive_utc(patient.check_datetime) > current_utc:
        return PatientStatus.FAILED.value

    # Rule 4: Notes mentioning "urgent" (case-insensitive)
    if patient.notes is not None and "urgent" in patient.notes.lower():
        return PatientStatus.CHECKED.value

    # Rule 5: Default
    return PatientStatus.PENDING.value
