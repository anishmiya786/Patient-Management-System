from datetime import datetime, timedelta

import pytest
from flask import Flask
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import BloodGroup, Patient, PatientStatus


def test_patient_defaults_and_timestamps(app: Flask) -> None:
    check_dt = datetime(2026, 11, 10, 9, 30, 0)
    patient = Patient(name="Jane Doe", age=42, check_datetime=check_dt)

    assert "Jane Doe" not in repr(patient)

    db.session.add(patient)
    db.session.commit()

    saved = db.session.get(Patient, patient.id)
    assert saved is not None
    assert saved.id is not None
    assert saved.name == "Jane Doe"
    assert saved.age == 42
    assert saved.notes is None
    assert saved.blood_group is None
    assert saved.check_datetime == check_dt
    assert saved.status == PatientStatus.PENDING
    assert saved.created_at is not None
    assert saved.created_at.tzinfo is None
    assert saved.updated_at is not None
    assert saved.updated_at.tzinfo is None
    assert "Jane Doe" not in repr(saved)


@pytest.mark.parametrize(
    "blood_group_str",
    ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"],
)
def test_patient_supports_all_allowed_blood_groups(
    app: Flask,
    blood_group_str: str,
) -> None:
    patient = Patient(
        name="Blood Test",
        age=30,
        check_datetime=datetime(2026, 11, 10, 9, 30, 0),
        blood_group=BloodGroup(blood_group_str),
    )
    db.session.add(patient)
    db.session.commit()

    saved = db.session.get(Patient, patient.id)
    assert saved is not None
    assert saved.blood_group == BloodGroup(blood_group_str)
    assert saved.to_dict()["blood_group"] == blood_group_str


@pytest.mark.parametrize("status_str", ["Pending", "Checked", "Failed"])
def test_patient_supports_all_allowed_statuses(app: Flask, status_str: str) -> None:
    patient = Patient(
        name="Status Test",
        age=25,
        check_datetime=datetime(2026, 11, 10, 9, 30, 0),
        status=PatientStatus(status_str),
    )
    db.session.add(patient)
    db.session.commit()

    saved = db.session.get(Patient, patient.id)
    assert saved is not None
    assert saved.status == PatientStatus(status_str)
    assert saved.to_dict()["status"] == status_str


def test_patient_to_dict_matches_api_contract(app: Flask) -> None:
    created_dt = datetime(2026, 11, 10, 9, 31, 12)
    patient = Patient(
        name="Jane Doe",
        age=42,
        notes="Urgent follow-up",
        check_datetime=datetime(2026, 11, 10, 9, 30, 0),
        blood_group=BloodGroup.AB_POS,
        status=PatientStatus.CHECKED,
        created_at=created_dt,
        updated_at=created_dt,
    )
    db.session.add(patient)
    db.session.commit()

    assert patient.to_dict() == {
        "id": patient.id,
        "name": "Jane Doe",
        "age": 42,
        "notes": "Urgent follow-up",
        "check_datetime": "2026-11-10T09:30:00",
        "blood_group": "AB+",
        "status": "Checked",
        "created_at": "2026-11-10T09:31:12",
        "updated_at": "2026-11-10T09:31:12",
    }


def test_patient_updated_at_changes_on_update(app: Flask) -> None:
    past_dt = datetime(2025, 1, 1, 0, 0, 0)
    patient = Patient(
        name="John Smith",
        age=50,
        check_datetime=past_dt,
        created_at=past_dt,
        updated_at=past_dt,
    )
    db.session.add(patient)
    db.session.commit()

    patient.notes = "Updated notes"
    db.session.commit()

    assert patient.created_at == past_dt
    assert patient.updated_at > past_dt + timedelta(seconds=1)


def test_patient_rejects_null_required_fields_at_db_level(app: Flask) -> None:
    patient = Patient(name=None, age=30, check_datetime=datetime(2026, 1, 1, 0, 0, 0))  # type: ignore[arg-type]
    db.session.add(patient)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
