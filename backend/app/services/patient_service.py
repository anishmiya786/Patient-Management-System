import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.exceptions import NotFoundError
from app.extensions import db
from app.models.patient import Patient, PatientStatus, utc_now_naive
from app.services.status_rules import evaluate_patient_status
from app.services.validation import validate_patient_payload

logger = logging.getLogger(__name__)


class PatientService:
    """Service layer managing Patient CRUD operations and transactions."""

    def list_patients(self) -> list[Patient]:
        """Return all patients ordered by id ascending (REQ-BE-013)."""
        stmt = select(Patient).order_by(Patient.id.asc())
        return list(db.session.scalars(stmt).all())

    def get_patient(self, patient_id: int) -> Patient:
        """Return a single patient by id or raise NotFoundError (REQ-BE-016)."""
        patient = db.session.get(Patient, patient_id)
        if patient is None:
            raise NotFoundError(f"Patient with id {patient_id} not found.")
        return patient

    def create_patient(self, payload: Any) -> Patient:
        """Validate input, compute status via rule engine, and persist a new patient."""
        validated = validate_patient_payload(payload, reject_id=True)

        patient = Patient(
            name=validated.name,
            age=validated.age,
            notes=validated.notes,
            check_datetime=validated.check_datetime,
            blood_group=validated.blood_group,
        )
        patient.status = PatientStatus(evaluate_patient_status(patient))

        try:
            db.session.add(patient)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            raise

        logger.info(
            "Patient created (id=%s, status=%s)",
            patient.id,
            patient.status.value,
        )
        return patient

    def update_patient(self, patient_id: int, payload: Any) -> Patient:
        """Full replace of the five input fields and recompute status (REQ-BE-014)."""
        patient = self.get_patient(patient_id)
        validated = validate_patient_payload(payload, reject_id=False)

        patient.name = validated.name
        patient.age = validated.age
        patient.notes = validated.notes
        patient.check_datetime = validated.check_datetime
        patient.blood_group = validated.blood_group
        patient.status = PatientStatus(evaluate_patient_status(patient))
        patient.updated_at = utc_now_naive()

        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            raise

        logger.info(
            "Patient updated (id=%s, status=%s)",
            patient.id,
            patient.status.value,
        )
        return patient

    def delete_patient(self, patient_id: int) -> None:
        """Delete an existing patient by id (REQ-BE-015)."""
        patient = self.get_patient(patient_id)

        try:
            db.session.delete(patient)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            raise

        logger.info("Patient deleted (id=%s)", patient_id)
