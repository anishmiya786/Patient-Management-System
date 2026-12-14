from typing import Any

from flask import request
from flask_restx import Namespace, Resource, fields

from app.models.patient import BloodGroup, PatientStatus
from app.services.patient_service import PatientService

patient_service = PatientService()

patients_ns = Namespace("patients", description="Patient Management API")

BLOOD_GROUP_VALUES = [member.value for member in BloodGroup]
PATIENT_STATUS_VALUES = [member.value for member in PatientStatus]

patient_input_model = patients_ns.model(
    "PatientInput",
    {
        "name": fields.String(
            required=True,
            description="Patient full name",
            example="Jane Doe",
        ),
        "age": fields.Integer(
            required=True,
            description="Patient age (integer; values < 0 or > 120 are stored as Failed)",
            example=42,
        ),
        "notes": fields.String(
            required=False,
            description="Optional clinical notes (containing 'urgent' sets status to Checked)",
            example="Urgent follow-up",
        ),
        "check_datetime": fields.String(
            required=True,
            description="ISO 8601 check datetime (naive values treated as UTC)",
            example="2026-11-10T09:30:00",
        ),
        "blood_group": fields.String(
            required=False,
            enum=BLOOD_GROUP_VALUES,
            description="Optional blood group",
            example="AB+",
        ),
    },
)

patient_response_model = patients_ns.model(
    "Patient",
    {
        "id": fields.Integer(
            readonly=True,
            description="Auto-generated patient ID",
            example=12,
        ),
        "name": fields.String(
            required=True,
            description="Patient full name",
            example="Jane Doe",
        ),
        "age": fields.Integer(
            required=True,
            description="Patient age",
            example=42,
        ),
        "notes": fields.String(
            description="Optional clinical notes (nullable)",
            example="Urgent follow-up",
        ),
        "check_datetime": fields.String(
            required=True,
            description="Naive UTC ISO 8601 check datetime",
            example="2026-11-10T09:30:00",
        ),
        "blood_group": fields.String(
            enum=BLOOD_GROUP_VALUES,
            description="Optional blood group (nullable)",
            example="AB+",
        ),
        "status": fields.String(
            readonly=True,
            enum=PATIENT_STATUS_VALUES,
            description="Server-computed status (read-only)",
            example="Checked",
        ),
        "created_at": fields.String(
            readonly=True,
            description="Creation timestamp (naive UTC ISO 8601)",
            example="2026-11-10T09:31:12",
        ),
        "updated_at": fields.String(
            readonly=True,
            description="Last update timestamp (naive UTC ISO 8601)",
            example="2026-11-10T09:31:12",
        ),
    },
)

error_model = patients_ns.model(
    "ErrorResponse",
    {
        "message": fields.String(
            required=True,
            description="Human-readable error message",
            example="Patient with id 999 not found.",
        ),
    },
)

validation_error_model = patients_ns.model(
    "ValidationErrorResponse",
    {
        "message": fields.String(
            required=True,
            description="Validation error summary",
            example="Validation failed.",
        ),
        "errors": fields.Raw(
            required=False,
            description="Optional field-level validation errors",
            example={"age": "Field 'age' must be an integer."},
        ),
    },
)

patient_batch_item_model = patients_ns.model(
    "PatientBatchItem",
    {
        "id": fields.Integer(
            required=False,
            description="Optional patient ID: present -> update existing; omitted/null -> create new",
            example=12,
        ),
        "name": fields.String(
            required=True,
            description="Patient full name",
            example="Jane Doe",
        ),
        "age": fields.Integer(
            required=True,
            description="Patient age (integer)",
            example=42,
        ),
        "notes": fields.String(
            required=False,
            description="Optional clinical notes",
            example="Urgent follow-up",
        ),
        "check_datetime": fields.String(
            required=True,
            description="ISO 8601 check datetime (naive values treated as UTC)",
            example="2026-11-10T09:30:00",
        ),
        "blood_group": fields.String(
            required=False,
            enum=BLOOD_GROUP_VALUES,
            description="Optional blood group",
            example="AB+",
        ),
    },
)

batch_failed_item_model = patients_ns.model(
    "BatchFailedItem",
    {
        "item": fields.Raw(
            required=True,
            description="The input item that failed",
        ),
        "reason": fields.String(
            required=True,
            description="Reason why the item failed",
            example="not found",
        ),
    },
)

upsert_batch_response_model = patients_ns.model(
    "UpsertBatchResult",
    {
        "success": fields.List(
            fields.Nested(patient_response_model),
            required=True,
            description="Patients successfully created or updated",
        ),
        "failed": fields.List(
            fields.Nested(batch_failed_item_model),
            required=True,
            description="Items that failed validation, lookup, or DB persistence",
        ),
    },
)


@patients_ns.route("")
class PatientListResource(Resource):
    @patients_ns.doc("list_patients")
    @patients_ns.response(200, "List of patients ordered by id ascending", [patient_response_model])
    def get(self) -> tuple[list[dict[str, Any]], int]:
        """Return all patients ordered by id ascending."""
        patients = patient_service.list_patients()
        return [patient.to_dict() for patient in patients], 200

    @patients_ns.doc("create_patient")
    @patients_ns.expect(patient_input_model, validate=False)
    @patients_ns.response(201, "Patient created", patient_response_model)
    @patients_ns.response(400, "Validation error", validation_error_model)
    def post(self) -> tuple[dict[str, Any], int]:
        """Create a new patient and compute status via the status rules engine."""
        payload = request.get_json(silent=True)
        patient = patient_service.create_patient(payload)
        return patient.to_dict(), 201


@patients_ns.route("/<int:patient_id>")
@patients_ns.param("patient_id", "The patient identifier")
class PatientDetailResource(Resource):
    @patients_ns.doc("get_patient")
    @patients_ns.response(200, "Patient found", patient_response_model)
    @patients_ns.response(404, "Patient not found", error_model)
    def get(self, patient_id: int) -> tuple[dict[str, Any], int]:
        """Return a single patient by id."""
        patient = patient_service.get_patient(patient_id)
        return patient.to_dict(), 200

    @patients_ns.doc("update_patient")
    @patients_ns.expect(patient_input_model, validate=False)
    @patients_ns.response(200, "Patient updated", patient_response_model)
    @patients_ns.response(400, "Validation error", validation_error_model)
    @patients_ns.response(404, "Patient not found", error_model)
    def put(self, patient_id: int) -> tuple[dict[str, Any], int]:
        """Full replace of the five patient input fields and recompute status."""
        payload = request.get_json(silent=True)
        patient = patient_service.update_patient(patient_id, payload)
        return patient.to_dict(), 200

    @patients_ns.doc("delete_patient")
    @patients_ns.response(204, "Patient deleted")
    @patients_ns.response(404, "Patient not found", error_model)
    def delete(self, patient_id: int) -> tuple[str, int]:
        """Delete a patient by id."""
        patient_service.delete_patient(patient_id)
        return "", 204


@patients_ns.route("/upsert-batch")
class PatientBatchUpsertResource(Resource):
    @patients_ns.doc("upsert_patients_batch")
    @patients_ns.expect([patient_batch_item_model], validate=False)
    @patients_ns.response(200, "Batch upsert completed (supports partial success)", upsert_batch_response_model)
    @patients_ns.response(400, "Request body is not a JSON list", error_model)
    def post(self) -> tuple[dict[str, list[dict[str, Any]]], int]:
        """Batch create/update patients with per-item partial success."""
        payload = request.get_json(silent=True)
        result = patient_service.upsert_batch(payload)
        return result, 200
