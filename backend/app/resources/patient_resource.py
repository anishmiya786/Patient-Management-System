from typing import Any

from flask import request
from flask_restx import Namespace, Resource, fields

from app.models.patient import BloodGroup, PatientStatus
from app.services.patient_service import PatientService
from app.services.validation import parse_pagination_params

patient_service = PatientService()
patients_ns = Namespace("patients", description="Patient Management API")

BLOOD_GROUP_VALUES = [member.value for member in BloodGroup]
PATIENT_STATUS_VALUES = [member.value for member in PatientStatus]

patient_input_model = patients_ns.model(
    "PatientInput",
    {
        "name": fields.String(required=True, description="Patient full name", example="Jane Doe"),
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

patient_response_model = patients_ns.inherit(
    "Patient",
    patient_input_model,
    {
        "id": fields.Integer(readonly=True, description="Auto-generated patient ID", example=12),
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

patient_batch_item_model = patients_ns.inherit(
    "PatientBatchItem",
    patient_input_model,
    {
        "id": fields.Integer(
            required=False,
            description="Optional patient ID: present -> update existing; omitted/null -> create new",
            example=12,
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
        "message": fields.String(required=True, description="Validation summary", example="Validation failed."),
        "errors": fields.Raw(
            required=False,
            description="Optional field-level validation errors",
            example={"age": "Field 'age' must be an integer."},
        ),
    },
)

batch_failed_item_model = patients_ns.model(
    "BatchFailedItem",
    {
        "item": fields.Raw(required=True, description="The input item that failed"),
        "reason": fields.String(required=True, description="Reason why the item failed", example="not found"),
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

paginated_patients_model = patients_ns.model(
    "PaginatedPatients",
    {
        "items": fields.List(fields.Nested(patient_response_model), required=True),
        "total": fields.Integer(required=True, example=12),
        "page": fields.Integer(required=True, example=1),
        "per_page": fields.Integer(required=True, example=5),
        "total_pages": fields.Integer(required=True, example=3),
    },
)


@patients_ns.route("")
class PatientListResource(Resource):
    @patients_ns.doc(
        "list_patients",
        params={
            "search": "Optional case-insensitive filter on name or notes (activates paginated response)",
            "page": "Optional 1-based page number (default 1 when paginated)",
            "per_page": "Optional page size 1-100 (default 5 when paginated)",
        },
    )
    @patients_ns.response(
        200,
        "Plain GET returns Patient[]; with search/page/per_page returns PaginatedPatients",
        [patient_response_model],
    )
    @patients_ns.response(400, "Invalid query parameters", validation_error_model)
    def get(self) -> tuple[list[dict[str, Any]] | dict[str, Any], int]:
        """Return all patients (plain GET) or server-side filtered & paginated results."""
        if not any(param in request.args for param in ("search", "page", "per_page")):
            patients = patient_service.list_patients()
            return [patient.to_dict() for patient in patients], 200

        search, page, per_page = parse_pagination_params(request.args)
        return patient_service.list_patients_paginated(
            search=search,
            page=page,
            per_page=per_page,
        ), 200

    @patients_ns.doc("create_patient")
    @patients_ns.expect(patient_input_model, validate=False)
    @patients_ns.response(201, "Patient created", patient_response_model)
    @patients_ns.response(400, "Validation error", validation_error_model)
    def post(self) -> tuple[dict[str, Any], int]:
        """Create a new patient and compute status via the status rules engine."""
        patient = patient_service.create_patient(request.get_json(silent=True))
        return patient.to_dict(), 201


@patients_ns.route("/<int:patient_id>")
@patients_ns.param("patient_id", "The patient identifier")
class PatientDetailResource(Resource):
    @patients_ns.doc("get_patient")
    @patients_ns.response(200, "Patient found", patient_response_model)
    @patients_ns.response(404, "Patient not found", error_model)
    def get(self, patient_id: int) -> tuple[dict[str, Any], int]:
        """Return a single patient by id."""
        return patient_service.get_patient(patient_id).to_dict(), 200

    @patients_ns.doc("update_patient")
    @patients_ns.expect(patient_input_model, validate=False)
    @patients_ns.response(200, "Patient updated", patient_response_model)
    @patients_ns.response(400, "Validation error", validation_error_model)
    @patients_ns.response(404, "Patient not found", error_model)
    def put(self, patient_id: int) -> tuple[dict[str, Any], int]:
        """Full replace of the five patient input fields and recompute status."""
        patient = patient_service.update_patient(patient_id, request.get_json(silent=True))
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
        return patient_service.upsert_batch(request.get_json(silent=True)), 200
