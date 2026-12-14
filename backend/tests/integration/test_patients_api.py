from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from flask.testing import FlaskClient

from app.config import AppConfig


def _past_iso(hours_ago: int = 2) -> str:
    dt = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0) - timedelta(hours=hours_ago)
    return dt.isoformat(timespec="seconds")


def _future_iso(hours_ahead: int = 24) -> str:
    dt = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0) + timedelta(hours=hours_ahead)
    return dt.isoformat(timespec="seconds")


def _valid_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": "Jane Doe",
        "age": 42,
        "notes": "Routine check",
        "check_datetime": _past_iso(),
        "blood_group": "AB+",
    }
    payload.update(overrides)
    return payload


class TestListAndCreatePatients:
    def test_get_patients_returns_empty_list_initially(self, client: FlaskClient) -> None:
        response = client.get("/patients")
        assert response.status_code == 200
        assert response.get_json() == []

    def test_post_patient_creates_pending_and_checked_patients(self, client: FlaskClient) -> None:
        resp1 = client.post("/patients", json=_valid_payload(notes="Routine check"))
        assert resp1.status_code == 201
        data1 = resp1.get_json()
        assert data1 is not None
        assert set(data1.keys()) == {
            "id",
            "name",
            "age",
            "notes",
            "check_datetime",
            "blood_group",
            "status",
            "created_at",
            "updated_at",
        }
        assert data1["status"] == "Pending"
        assert data1["blood_group"] == "AB+"

        resp2 = client.post(
            "/patients",
            json={
                "name": "John Smith",
                "age": 35,
                "notes": "URGENT follow-up",
                "check_datetime": _past_iso(),
            },
        )
        assert resp2.status_code == 201
        data2 = resp2.get_json()
        assert data2 is not None
        assert data2["status"] == "Checked"
        assert data2["blood_group"] is None

        list_resp = client.get("/patients")
        assert list_resp.status_code == 200
        patients = list_resp.get_json()
        assert patients is not None
        assert [p["id"] for p in patients] == [data1["id"], data2["id"]]
        assert patients[0]["id"] < patients[1]["id"]

    @pytest.mark.parametrize(
        "overrides",
        [
            {"age": 150},
            {"age": -3},
            {"name": ""},
            {"name": "   "},
            {"name": "A"},
            {"name": "J4ne"},
            {"check_datetime": _future_iso()},
        ],
    )
    def test_post_patient_stores_business_rule_failures_as_failed(
        self,
        client: FlaskClient,
        overrides: dict[str, Any],
    ) -> None:
        response = client.post("/patients", json=_valid_payload(**overrides))
        assert response.status_code == 201
        data = response.get_json()
        assert data is not None
        assert data["status"] == "Failed"

        # Confirm persisted in DB
        fetched = client.get(f"/patients/{data['id']}")
        assert fetched.status_code == 200
        assert fetched.get_json()["status"] == "Failed"

    def test_post_patient_ignores_client_provided_status(self, client: FlaskClient) -> None:
        resp_failed = client.post(
            "/patients",
            json=_valid_payload(age=150, status="Checked"),
        )
        assert resp_failed.status_code == 201
        assert resp_failed.get_json()["status"] == "Failed"

        resp_pending = client.post(
            "/patients",
            json=_valid_payload(notes="Normal visit", status="Failed"),
        )
        assert resp_pending.status_code == 201
        assert resp_pending.get_json()["status"] == "Pending"

    def test_post_patient_normalizes_timezone_aware_datetime_to_naive_utc(
        self,
        client: FlaskClient,
    ) -> None:
        resp = client.post(
            "/patients",
            json=_valid_payload(check_datetime="2025-11-10T15:15:00+05:45"),
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data is not None
        assert data["check_datetime"] == "2025-11-10T09:30:00"

    @pytest.mark.parametrize(
        ("payload", "expected_error_field"),
        [
            (_valid_payload(id=1), "id"),
            (_valid_payload(id=None), "id"),
            (_valid_payload(age="abc"), "age"),
            (_valid_payload(age=True), "age"),
            (_valid_payload(age=42.5), "age"),
            (_valid_payload(name=123), "name"),
            (_valid_payload(check_datetime="not-a-date"), "check_datetime"),
            (_valid_payload(blood_group="X+"), "blood_group"),
            (_valid_payload(blood_group=""), "blood_group"),
            (_valid_payload(notes=123), "notes"),
            ({"age": 30, "check_datetime": "2025-01-01T10:00:00"}, "name"),
            ({"name": "Jane", "check_datetime": "2025-01-01T10:00:00"}, "age"),
            ({"name": "Jane", "age": 30}, "check_datetime"),
        ],
    )
    def test_post_patient_validation_errors_return_400_and_store_nothing(
        self,
        client: FlaskClient,
        payload: dict[str, Any],
        expected_error_field: str,
    ) -> None:
        response = client.post("/patients", json=payload)
        assert response.status_code == 400
        body = response.get_json()
        assert body is not None
        assert "message" in body
        assert expected_error_field in body["errors"]

        assert client.get("/patients").get_json() == []

    def test_post_patient_rejects_non_object_json_body(self, client: FlaskClient) -> None:
        response = client.post("/patients", json=[_valid_payload()])
        assert response.status_code == 400
        assert "message" in response.get_json()


class TestSinglePatientOperations:
    def test_get_single_patient_and_404(self, client: FlaskClient) -> None:
        created = client.post("/patients", json=_valid_payload()).get_json()
        assert created is not None

        ok_resp = client.get(f"/patients/{created['id']}")
        assert ok_resp.status_code == 200
        assert ok_resp.get_json() == created

        missing_resp = client.get("/patients/99999")
        assert missing_resp.status_code == 404
        assert "message" in missing_resp.get_json()

    def test_put_patient_full_replace_clears_omitted_optionals_and_recomputes_status(
        self,
        client: FlaskClient,
    ) -> None:
        created = client.post(
            "/patients",
            json=_valid_payload(notes="Urgent check", blood_group="O+"),
        ).get_json()
        assert created is not None
        assert created["status"] == "Checked"
        patient_id = created["id"]

        # Omit optional fields `notes` and `blood_group`, include ignored fields id/status/timestamps
        put_resp = client.put(
            f"/patients/{patient_id}",
            json={
                "id": 999,
                "name": "Jane Updated",
                "age": 45,
                "check_datetime": _past_iso(),
                "status": "Failed",
                "created_at": "2000-01-01T00:00:00",
                "updated_at": "2000-01-01T00:00:00",
            },
        )
        assert put_resp.status_code == 200
        updated = put_resp.get_json()
        assert updated is not None
        assert updated["id"] == patient_id
        assert updated["name"] == "Jane Updated"
        assert updated["age"] == 45
        assert updated["notes"] is None
        assert updated["blood_group"] is None
        assert updated["status"] == "Pending"
        assert updated["created_at"] == created["created_at"]

    def test_put_patient_missing_required_field_returns_400_without_modifying_record(
        self,
        client: FlaskClient,
    ) -> None:
        created = client.post("/patients", json=_valid_payload()).get_json()
        assert created is not None

        resp = client.put(
            f"/patients/{created['id']}",
            json={"name": "Only Name"},
        )
        assert resp.status_code == 400
        body = resp.get_json()
        assert "age" in body["errors"]
        assert "check_datetime" in body["errors"]

        unchanged = client.get(f"/patients/{created['id']}").get_json()
        assert unchanged["name"] == created["name"]

    def test_put_unknown_patient_returns_404(self, client: FlaskClient) -> None:
        resp = client.put("/patients/99999", json=_valid_payload())
        assert resp.status_code == 404
        assert "message" in resp.get_json()

    def test_delete_patient_returns_204_and_404_when_missing(self, client: FlaskClient) -> None:
        created = client.post("/patients", json=_valid_payload()).get_json()
        assert created is not None

        del_resp = client.delete(f"/patients/{created['id']}")
        assert del_resp.status_code == 204
        assert del_resp.data == b""

        assert client.get(f"/patients/{created['id']}").status_code == 404
        missing_del = client.delete(f"/patients/{created['id']}")
        assert missing_del.status_code == 404
        assert "message" in missing_del.get_json()


def test_swagger_documents_patient_crud_endpoints_and_models(client: FlaskClient) -> None:
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    spec_resp = client.get("/swagger.json")
    assert spec_resp.status_code == 200
    spec = spec_resp.get_json()
    assert spec is not None

    assert "/patients" in spec["paths"]
    assert "get" in spec["paths"]["/patients"]
    assert "post" in spec["paths"]["/patients"]

    assert "/patients/{patient_id}" in spec["paths"]
    assert "get" in spec["paths"]["/patients/{patient_id}"]
    assert "put" in spec["paths"]["/patients/{patient_id}"]
    assert "delete" in spec["paths"]["/patients/{patient_id}"]

    assert "PatientInput" in spec["definitions"]
    assert "Patient" in spec["definitions"]


class TestServerSideSearchAndPagination:
    def test_plain_get_patients_still_returns_raw_array(self, client: FlaskClient) -> None:
        for idx in range(7):
            client.post("/patients", json=_valid_payload(name=f"Patient {chr(65 + idx)}"))

        plain_resp = client.get("/patients")
        assert plain_resp.status_code == 200
        plain_body = plain_resp.get_json()
        assert isinstance(plain_body, list)
        assert len(plain_body) == 7

    def test_paginated_get_patients_returns_exact_slices_and_metadata(
        self,
        client: FlaskClient,
    ) -> None:
        for idx in range(7):
            client.post(
                "/patients",
                json=_valid_payload(
                    name=f"Patient {chr(65 + idx)}",
                    notes="Urgent cardiology" if idx in {1, 5} else "Routine check",
                ),
            )

        page1 = client.get("/patients?page=1&per_page=5").get_json()
        assert page1 is not None
        assert len(page1["items"]) == 5
        assert page1["total"] == 7
        assert page1["page"] == 1
        assert page1["per_page"] == 5
        assert page1["total_pages"] == 2
        assert [p["name"] for p in page1["items"]] == [
            "Patient A",
            "Patient B",
            "Patient C",
            "Patient D",
            "Patient E",
        ]

        page2 = client.get("/patients?page=2&per_page=5").get_json()
        assert page2 is not None
        assert len(page2["items"]) == 2
        assert page2["total"] == 7
        assert page2["page"] == 2
        assert [p["name"] for p in page2["items"]] == ["Patient F", "Patient G"]

        empty_page = client.get("/patients?page=99&per_page=5").get_json()
        assert empty_page is not None
        assert empty_page["items"] == []
        assert empty_page["total"] == 7
        assert empty_page["total_pages"] == 2

    def test_server_side_search_filters_by_name_and_notes_and_escapes_wildcards(
        self,
        client: FlaskClient,
    ) -> None:
        client.post("/patients", json=_valid_payload(name="Jane Doe", notes="Routine"))
        client.post("/patients", json=_valid_payload(name="Maya Gurung", notes="Cardiology review"))
        client.post("/patients", json=_valid_payload(name="John Smith", notes="100% recovery"))

        by_name = client.get("/patients?search=JANE&page=1&per_page=5").get_json()
        assert by_name is not None
        assert by_name["total"] == 1
        assert by_name["items"][0]["name"] == "Jane Doe"

        by_notes = client.get("/patients?search=cardiology").get_json()
        assert by_notes is not None
        assert by_notes["total"] == 1
        assert by_notes["items"][0]["name"] == "Maya Gurung"
        assert by_notes["per_page"] == 5

        # Literal '%' should match ONLY the record containing '%', not act as a SQL wildcard
        wildcard = client.get("/patients?search=%25").get_json()
        assert wildcard is not None
        assert wildcard["total"] == 1
        assert wildcard["items"][0]["name"] == "John Smith"

    @pytest.mark.parametrize(
        ("query", "expected_field"),
        [
            ("page=0", "page"),
            ("page=-1", "page"),
            ("page=abc", "page"),
            ("per_page=0", "per_page"),
            ("per_page=101", "per_page"),
            ("per_page=xyz", "per_page"),
        ],
    )
    def test_invalid_pagination_query_params_return_400(
        self,
        client: FlaskClient,
        query: str,
        expected_field: str,
    ) -> None:
        resp = client.get(f"/patients?{query}")
        assert resp.status_code == 400
        body = resp.get_json()
        assert body is not None
        assert expected_field in body["errors"]


class TestSecurityAndErrorHandling:
    def test_security_headers_and_cors_allowlist(self, client: FlaskClient) -> None:
        allowed = client.get("/patients", headers={"Origin": "http://localhost:4200"})
        assert allowed.status_code == 200
        assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:4200"
        assert allowed.headers.get("X-Content-Type-Options") == "nosniff"
        assert allowed.headers.get("X-Frame-Options") == "DENY"
        assert allowed.headers.get("Cache-Control") == "no-store"

        blocked = client.get("/patients", headers={"Origin": "https://evil.example.com"})
        assert blocked.status_code == 200
        assert blocked.headers.get("Access-Control-Allow-Origin") is None

    def test_overlong_name_returns_400(self, client: FlaskClient) -> None:
        resp = client.post("/patients", json=_valid_payload(name="A" * 256))
        assert resp.status_code == 400
        assert "name" in resp.get_json()["errors"]

    def test_production_env_forces_debug_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("APP_DEBUG", "true")
        cfg = AppConfig.from_env(testing=False)
        assert cfg.debug is False

    def test_unknown_route_and_disallowed_method_return_json(self, client: FlaskClient) -> None:
        not_found = client.get("/does-not-exist")
        assert not_found.status_code == 404
        assert "message" in not_found.get_json()

        not_allowed = client.patch("/patients")
        assert not_allowed.status_code == 405
        assert "message" in not_allowed.get_json()
