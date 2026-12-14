from typing import Any

from flask import request
from flask_restx import Namespace, Resource, fields

from app.exceptions import ValidationError
from app.models.patient import BloodGroup, PatientStatus
from app.services.patient_service import PatientService

MAX_PER_PAGE = 100
DEFAULT_PER_PAGE = 5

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

paginated_patients_model = patients_ns.model(
    "PaginatedPatients",
    {
        "items": fields.List(
            fields.Nested(patient_response_model),
            required=True,
            description="Patients in the requested page",
        ),
        "total": fields.Integer(
            required=True,
            description="Total matching patients",
            example=12,
        ),
        "page": fields.Integer(
            required=True,
            description="Current 1-based page number",
            example=1,
        ),
        "per_page": fields.Integer(
            required=True,
            description="Page size (1-100)",
            example=5,
        ),
        "total_pages": fields.Integer(
            required=True,
            description="Total number of pages",
            example=3,
        ),
    },
)


def _parse_pagination_params() -> tuple[str | None, int, int]:
    """Validate optional search, page, and per_page query parameters."""
    errors: dict[str, str] = {}
    search = request.args.get("search", type=str)

    page = 1
    raw_page = request.args.get("page")
    if raw_page is not None and raw_page != "":
        try:
            page = int(raw_page)
            if page < 1:
                errors["page"] = "Query parameter 'page' must be an integer >= 1."
        except ValueError:
            errors["page"] = "Query parameter 'page' must be an integer >= 1."

    per_page = DEFAULT_PER_PAGE
    raw_per_page = request.args.get("per_page")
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
        has_pagination_query = any(
            param in request.args for param in ("search", "page", "per_page")
        )
        if not has_pagination_query:
            patients = patient_service.list_patients()
            return [patient.to_dict() for patient in patients], 200

        search, page, per_page = _parse_pagination_params()
        paginated = patient_service.list_patients_paginated(
            search=search,
            page=page,
            per_page=per_page,
        )
        return paginated, 200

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
