from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest

from app.models import Patient
from app.services.status_rules import evaluate_patient_status

FIXED_NOW = datetime(2026, 11, 10, 12, 0, 0)


@dataclass
class PatientStub:
    age: int = 35
    name: str = "Jane Doe"
    check_datetime: datetime = FIXED_NOW - timedelta(hours=1)
    notes: str | None = None


class TestRule1Age:
    @pytest.mark.parametrize("age", [-100, -3, -1, 121, 150, 999])
    def test_out_of_range_age_returns_failed(self, age: int) -> None:
        patient = PatientStub(age=age)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"

    @pytest.mark.parametrize("age", [0, 1, 42, 119, 120])
    def test_valid_age_boundaries_do_not_fail(self, age: int) -> None:
        patient = PatientStub(age=age)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Pending"


class TestRule2Name:
    @pytest.mark.parametrize(
        "name",
        ["", " ", "   ", "A", " A ", "J4ne", "Jane2", "0", "12345", "Dr. 9"],
    )
    def test_invalid_name_returns_failed(self, name: str) -> None:
        patient = PatientStub(name=name)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"

    @pytest.mark.parametrize("name", ["Al", "Jane Doe", "O'Connor", "Dr. Mary-Jane"])
    def test_valid_name_passes_rule_2(self, name: str) -> None:
        patient = PatientStub(name=name)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Pending"


class TestRule3CheckDatetime:
    def test_future_naive_utc_datetime_returns_failed(self) -> None:
        patient = PatientStub(check_datetime=FIXED_NOW + timedelta(seconds=1))
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"

    def test_exact_current_utc_datetime_passes_rule_3(self) -> None:
        patient = PatientStub(check_datetime=FIXED_NOW)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Pending"

    def test_past_naive_utc_datetime_passes_rule_3(self) -> None:
        patient = PatientStub(check_datetime=FIXED_NOW - timedelta(days=2))
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Pending"

    def test_timezone_aware_datetime_compared_in_utc(self) -> None:
        # 17:44+05:45 == 11:59 UTC (1 minute BEFORE FIXED_NOW 12:00 UTC) -> valid
        nepal_tz = timezone(timedelta(hours=5, minutes=45))
        past_nepal = datetime(2026, 11, 10, 17, 44, 0, tzinfo=nepal_tz)
        assert evaluate_patient_status(PatientStub(check_datetime=past_nepal), now=FIXED_NOW) == "Pending"

        # 17:46+05:45 == 12:01 UTC (1 minute AFTER FIXED_NOW 12:00 UTC) -> future -> Failed
        future_nepal = datetime(2026, 11, 10, 17, 46, 0, tzinfo=nepal_tz)
        assert evaluate_patient_status(PatientStub(check_datetime=future_nepal), now=FIXED_NOW) == "Failed"


class TestRule4NotesAndRule5Default:
    @pytest.mark.parametrize(
        "notes",
        ["urgent", "URGENT", "Urgent follow-up", "Needs uRgEnT review!"],
    )
    def test_notes_containing_urgent_returns_checked(self, notes: str) -> None:
        patient = PatientStub(notes=notes)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Checked"

    @pytest.mark.parametrize("notes", [None, "", "   ", "Routine checkup"])
    def test_non_urgent_or_empty_notes_returns_pending(self, notes: str | None) -> None:
        patient = PatientStub(notes=notes)
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Pending"


class TestRulePrecedence:
    def test_rule_1_age_beats_rule_4_urgent_notes(self) -> None:
        patient = PatientStub(age=150, notes="Urgent follow-up")
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"

    def test_rule_2_name_beats_rule_4_urgent_notes(self) -> None:
        patient = PatientStub(name="J4ne", notes="Urgent follow-up")
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"

    def test_rule_3_future_date_beats_rule_4_urgent_notes(self) -> None:
        patient = PatientStub(
            check_datetime=FIXED_NOW + timedelta(hours=1),
            notes="Urgent follow-up",
        )
        assert evaluate_patient_status(patient, now=FIXED_NOW) == "Failed"


def test_evaluate_patient_status_works_directly_with_orm_model_and_default_clock() -> None:
    past_utc = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)
    patient = Patient(
        name="Jane Doe",
        age=42,
        notes="Urgent follow-up",
        check_datetime=past_utc,
    )
    assert evaluate_patient_status(patient) == "Checked"

    future_utc = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=2)
    future_patient = Patient(
        name="Jane Doe",
        age=42,
        notes="Urgent follow-up",
        check_datetime=future_utc,
    )
    assert evaluate_patient_status(future_patient) == "Failed"
