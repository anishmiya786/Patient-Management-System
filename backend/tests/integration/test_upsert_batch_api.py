from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import patch

import pytest
from flask.testing import FlaskClient
from sqlalchemy.exc import IntegrityError

from app.extensions import db


def _past_iso(hours_ago: int = 2) -> str:
    dt = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0) - timedelta(hours=hours_ago)
    return dt.isoformat(timespec="seconds")


def _valid_item(**overrides: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "name": "Jane Doe",
        "age": 42,
        "notes": "Routine check",
        "check_datetime": _past_iso(),
        "blood_group": "AB+",
    }
    item.update(overrides)
    return item


@pytest.mark.parametrize("bad_body", [{"name": "Not a list"}, "string", 123])
def test_upsert_batch_rejects_non_list_body_with_400(
    client: FlaskClient,
    bad_body: Any,
) -> None:
    response = client.post("/patients/upsert-batch", json=bad_body)
    assert response.status_code == 400
    body = response.get_json()
    assert body is not None
    assert "message" in body


def test_upsert_batch_empty_list_returns_200(client: FlaskClient) -> None:
    response = client.post("/patients/upsert-batch", json=[])
    assert response.status_code == 200
    assert response.get_json() == {"success": [], "failed": []}


def test_upsert_batch_mixed_create_update_status_rules_and_partial_failures(
    client: FlaskClient,
) -> None:
    # Seed one existing patient to update
    existing = client.post(
        "/patients",
        json=_valid_item(name="Existing Patient", notes="Urgent initial", blood_group="O+"),
    ).get_json()
    assert existing is not None
    assert existing["status"] == "Checked"
    existing_id = existing["id"]

    batch_payload: list[Any] = [
        # 1. Create new valid Pending patient (no id)
        _valid_item(name="Alice Smith", age=30, notes="Normal visit"),
        # 2. Create new Checked patient with explicit id: null (treated as create)
        _valid_item(id=None, name="Bob Jones", age=45, notes="Urgent review", status="Failed"),
        # 3. Create patient violating business rule (age=150) -> stored in `success` with status Failed
        _valid_item(name="Old Record", age=150, status="Checked"),
        # 4. Update existing patient (omitted optional fields become null; status recomputed)
        {
            "id": existing_id,
            "name": "Existing Updated",
            "age": 40,
            "check_datetime": _past_iso(),
            "status": "Failed",
        },
        # 5. Unknown id -> fails with reason "not found", MUST NOT create
        _valid_item(id=99999, name="Ghost Patient"),
        # 6. Validation error (invalid age type) -> fails only this item
        _valid_item(name="Bad Age", age="not-an-int"),
        # 7. Validation error (invalid blood group) -> fails only this item
        _valid_item(name="Bad Blood", blood_group="Z+"),
        # 8. Invalid id type (string & boolean) -> fails only these items
        _valid_item(id="abc", name="String ID"),
        _valid_item(id=True, name="Bool ID"),
        # 9. Non-object list entry -> fails only this item
        "not-an-object",
    ]

    response = client.post("/patients/upsert-batch", json=batch_payload)
    assert response.status_code == 200
    body = response.get_json()
    assert body is not None

    success_items = body["success"]
    failed_items = body["failed"]

    assert len(success_items) == 4
    assert len(failed_items) == 6

    by_name = {item["name"]: item for item in success_items}
    assert by_name["Alice Smith"]["status"] == "Pending"
    assert by_name["Bob Jones"]["status"] == "Checked"
    assert by_name["Old Record"]["status"] == "Failed"

    updated_existing = by_name["Existing Updated"]
    assert updated_existing["id"] == existing_id
    assert updated_existing["notes"] is None
    assert updated_existing["blood_group"] is None
    assert updated_existing["status"] == "Pending"

    # Verify unknown id failed with exact reason "not found" and was NOT created
    not_found_entry = failed_items[0]
    assert not_found_entry["item"]["id"] == 99999
    assert not_found_entry["reason"] == "not found"
    assert client.get("/patients/99999").status_code == 404

    # Verify total persisted rows == 4 (1 updated existing + 3 created)
    all_patients = client.get("/patients").get_json()
    assert all_patients is not None
    assert len(all_patients) == 4


def test_upsert_batch_returns_200_even_when_all_items_fail(client: FlaskClient) -> None:
    response = client.post(
        "/patients/upsert-batch",
        json=[
            _valid_item(id=88888, name="Missing"),
            {"name": "Missing Required Fields"},
        ],
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body is not None
    assert body["success"] == []
    assert len(body["failed"]) == 2
    assert body["failed"][0]["reason"] == "not found"


def test_upsert_batch_isolates_db_error_to_single_item(client: FlaskClient) -> None:
    original_flush = db.session.flush
    call_count = 0

    def flaky_flush(*args: Any, **kwargs: Any) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise IntegrityError("INSERT", {}, Exception("simulated db error"))
        original_flush(*args, **kwargs)

    with patch.object(db.session, "flush", side_effect=flaky_flush):
        response = client.post(
            "/patients/upsert-batch",
            json=[
                _valid_item(name="First Valid"),
                _valid_item(name="Second DB Failure"),
                _valid_item(name="Third Valid"),
            ],
        )

    assert response.status_code == 200
    body = response.get_json()
    assert body is not None
    assert [p["name"] for p in body["success"]] == ["First Valid", "Third Valid"]
    assert len(body["failed"]) == 1
    assert body["failed"][0]["item"]["name"] == "Second DB Failure"
    assert "Database error" in body["failed"][0]["reason"]

    # Confirm the 2 valid rows actually persisted
    all_patients = client.get("/patients").get_json()
    assert [p["name"] for p in all_patients] == ["First Valid", "Third Valid"]


def test_swagger_documents_upsert_batch_endpoint(client: FlaskClient) -> None:
    spec = client.get("/swagger.json").get_json()
    assert spec is not None
    assert "/patients/upsert-batch" in spec["paths"]
    assert "post" in spec["paths"]["/patients/upsert-batch"]
    assert "PatientBatchItem" in spec["definitions"]
    assert "UpsertBatchResult" in spec["definitions"]
