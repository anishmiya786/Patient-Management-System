import logging
import math
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError

from app.exceptions import NotFoundError, ValidationError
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

    def list_patients_paginated(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        per_page: int = 5,
    ) -> dict[str, Any]:
        """Server-side search (name/notes) and pagination ordered by id asc (REQ-BONUS-003)."""
        base_filter = []
        cleaned_search = (search or "").strip()
        if cleaned_search:
            escaped = (
                cleaned_search.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            pattern = f"%{escaped}%"
            base_filter.append(
                or_(
                    Patient.name.ilike(pattern, escape="\\"),
                    Patient.notes.ilike(pattern, escape="\\"),
                )
            )

        count_stmt = select(func.count()).select_from(Patient)
        items_stmt = select(Patient).order_by(Patient.id.asc())
        for condition in base_filter:
            count_stmt = count_stmt.where(condition)
            items_stmt = items_stmt.where(condition)

        total = int(db.session.scalar(count_stmt) or 0)
        total_pages = math.ceil(total / per_page) if total > 0 else 0
        offset = (page - 1) * per_page

        items = list(db.session.scalars(items_stmt.offset(offset).limit(per_page)).all())

        return {
            "items": [patient.to_dict() for patient in items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages,
        }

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

    def upsert_batch(self, payload: Any) -> dict[str, list[dict[str, Any]]]:
        """Batch create/update patients with per-item partial success (REQ-BE-018 to REQ-BE-020)."""
        if not isinstance(payload, list):
            raise ValidationError("Request body must be a JSON list of patient items.")

        success: list[dict[str, Any]] = []
        failed: list[dict[str, Any]] = []

        for item in payload:
            if not isinstance(item, dict):
                failed.append({"item": item, "reason": "Item must be a JSON object."})
                continue

            raw_id = item.get("id")
            is_update = raw_id is not None

            if is_update and (isinstance(raw_id, bool) or not isinstance(raw_id, int)):
                failed.append({"item": item, "reason": "Field 'id' must be an integer."})
                continue

            existing_patient: Patient | None = None
            if is_update:
                existing_patient = db.session.get(Patient, raw_id)
                if existing_patient is None:
                    failed.append({"item": item, "reason": "not found"})
                    continue

            try:
                validated = validate_patient_payload(item, reject_id=False)
            except ValidationError as exc:
                reason = (
                    "; ".join(exc.errors.values())
                    if exc.errors
                    else exc.message
                )
                failed.append({"item": item, "reason": reason})
                continue

            try:
                with db.session.begin_nested():
                    if existing_patient is not None:
                        existing_patient.name = validated.name
                        existing_patient.age = validated.age
                        existing_patient.notes = validated.notes
                        existing_patient.check_datetime = validated.check_datetime
                        existing_patient.blood_group = validated.blood_group
                        existing_patient.status = PatientStatus(
                            evaluate_patient_status(existing_patient)
                        )
                        existing_patient.updated_at = utc_now_naive()
                        target_patient = existing_patient
                    else:
                        new_patient = Patient(
                            name=validated.name,
                            age=validated.age,
                            notes=validated.notes,
                            check_datetime=validated.check_datetime,
                            blood_group=validated.blood_group,
                        )
                        new_patient.status = PatientStatus(
                            evaluate_patient_status(new_patient)
                        )
                        db.session.add(new_patient)
                        target_patient = new_patient

                    db.session.flush()
                db.session.commit()
            except SQLAlchemyError as exc:
                db.session.rollback()
                logger.warning(
                    "Batch upsert DB error skipped item (error=%s)",
                    type(exc).__name__,
                )
                failed.append(
                    {"item": item, "reason": "Database error while saving patient."}
                )
                continue

            success.append(target_patient.to_dict())

        logger.info(
            "Batch upsert completed (success=%d, failed=%d)",
            len(success),
            len(failed),
        )
        return {"success": success, "failed": failed}
