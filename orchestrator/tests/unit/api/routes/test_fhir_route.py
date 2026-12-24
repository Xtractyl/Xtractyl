# orchestrator/tests/unit/api/routes/test_fhir_route.py
import pytest
from app import create_app
from domain.errors import ExternalServiceError, InvalidState, NotFound, ValidationFailed


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


VALID_BODY = {
    "project": "my_project",
    "query_key": "all_document_bundles",
    "date_from": "2018-01-01",
    "date_to": "2018-12-31",
    "max_sample_size": 50,
}


# --- fhir/import/bundles ---


def test_fhir_import_bundles_missing_fields_returns_422(client):
    res = client.post("/fhir/import/bundles", json={})
    assert res.status_code == 422


def test_fhir_import_bundles_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.start_fhir_bundle_import",
        lambda cmd, **kwargs: {"wrong_field": "oops"},
    )
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_import_bundles_returns_200(client, monkeypatch):
    seen = {}

    def fake_start(cmd, **kwargs):
        seen["cmd"] = cmd
        return {"job_id": 1, "status": "planning"}

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", fake_start)
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 200
    assert res.get_json() == {"job_id": 1, "status": "planning"}
    assert seen["cmd"].min_sample_size == 1
    assert seen["cmd"].query_key == "all_document_bundles"


def test_fhir_import_bundles_unknown_query_returns_404(client, monkeypatch):
    def not_found(cmd, **kwargs):
        raise NotFound(code="FHIR_QUERY_NOT_FOUND", message="FHIR query not found.")

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", not_found)
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 404
    assert res.get_json()["error"] == "FHIR_QUERY_NOT_FOUND"


def test_fhir_import_bundles_query_with_wrong_source_returns_422(client, monkeypatch):
    def wrong_source(cmd, **kwargs):
        raise ValidationFailed(code="FHIR_QUERY_WRONG_SOURCE", message="Wrong source.")

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", wrong_source)
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 422
    assert res.get_json()["error"] == "FHIR_QUERY_WRONG_SOURCE"


def test_fhir_import_bundles_queue_failure_returns_502(client, monkeypatch):
    def fail(cmd, **kwargs):
        raise ExternalServiceError(code="REDIS_UNAVAILABLE", message="Could not push job.")

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", fail)
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 502
    assert res.get_json()["error"] == "REDIS_UNAVAILABLE"


# --- fhir/queries ---


def test_fhir_queries_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr("api.routes.fhir.list_fhir_queries", lambda registry: {"wrong_field": 1})
    res = client.get("/fhir/queries")
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_queries_returns_200(client, monkeypatch):
    summary = {
        "key": "all_document_bundles",
        "name": "All document bundles",
        "description": "Document bundles within the requested period.",
        "source": "fhir_html",
    }
    monkeypatch.setattr(
        "api.routes.fhir.list_fhir_queries", lambda registry: {"queries": [summary]}
    )
    res = client.get("/fhir/queries")
    assert res.status_code == 200
    assert res.get_json() == {"queries": [summary]}


def test_fhir_queries_lists_the_shipped_queries(client):
    res = client.get("/fhir/queries")
    assert res.status_code == 200
    keys = [query["key"] for query in res.get_json()["queries"]]
    assert "all_document_bundles" in keys


# --- fhir/status ---


def test_fhir_status_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.get_fhir_import_status",
        lambda cmd, **kwargs: {"wrong_field": "oops"},
    )
    res = client.get("/fhir/status/1")
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_status_returns_200(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.get_fhir_import_status",
        lambda cmd, **kwargs: {
            "job_id": 1,
            "status": "planning",
            "query_key": "all_document_bundles",
            "total_files": None,
            "imported_files": 0,
            "candidates_found": None,
            "error": None,
        },
    )
    res = client.get("/fhir/status/1")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "planning"
    assert data["query_key"] == "all_document_bundles"
    assert data["total_files"] is None


def test_fhir_status_unknown_job_returns_404(client, monkeypatch):
    def not_found(cmd, **kwargs):
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")

    monkeypatch.setattr("api.routes.fhir.get_fhir_import_status", not_found)
    res = client.get("/fhir/status/99")
    assert res.status_code == 404
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_FOUND"


# --- fhir/callback/plan ---

PLAN_BODY = {
    "job_id": 1,
    "success": True,
    "candidates_found": 2,
    "identifiers": ["id-1", "id-2"],
}


def test_fhir_plan_callback_missing_fields_returns_422(client):
    res = client.post("/fhir/callback/plan", json={})
    assert res.status_code == 422


def test_fhir_plan_callback_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.handle_fhir_plan_callback",
        lambda cmd, **kwargs: {"wrong_field": "oops"},
    )
    res = client.post("/fhir/callback/plan", json=PLAN_BODY)
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_plan_callback_unknown_job_returns_404(client, monkeypatch):
    def not_found(cmd, **kwargs):
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")

    monkeypatch.setattr("api.routes.fhir.handle_fhir_plan_callback", not_found)
    res = client.post("/fhir/callback/plan", json=PLAN_BODY)
    assert res.status_code == 404
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_FOUND"


def test_fhir_plan_callback_import_not_planning_returns_409(client, monkeypatch):
    def conflict(cmd, **kwargs):
        raise InvalidState(code="FHIR_IMPORT_NOT_PLANNING", message="Already importing.")

    monkeypatch.setattr("api.routes.fhir.handle_fhir_plan_callback", conflict)
    res = client.post("/fhir/callback/plan", json=PLAN_BODY)
    assert res.status_code == 409
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_PLANNING"


# --- fhir/cancel ---


def test_fhir_cancel_missing_fields_returns_422(client):
    res = client.post("/fhir/cancel", json={})
    assert res.status_code == 422


def test_fhir_cancel_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.cancel_fhir_import",
        lambda cmd, **kwargs: {"wrong_field": "oops"},
    )
    res = client.post("/fhir/cancel", json={"job_id": 1})
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_cancel_returns_200(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.cancel_fhir_import",
        lambda cmd, **kwargs: {"job_id": 1, "status": "cancelled"},
    )
    res = client.post("/fhir/cancel", json={"job_id": 1})
    assert res.status_code == 200
    assert res.get_json() == {"job_id": 1, "status": "cancelled"}


def test_fhir_cancel_unknown_job_returns_404(client, monkeypatch):
    def not_found(cmd, **kwargs):
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")

    monkeypatch.setattr("api.routes.fhir.cancel_fhir_import", not_found)
    res = client.post("/fhir/cancel", json={"job_id": 1})
    assert res.status_code == 404
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_FOUND"


def test_fhir_cancel_not_cancellable_returns_409(client, monkeypatch):
    def conflict(cmd, **kwargs):
        raise InvalidState(code="FHIR_IMPORT_NOT_CANCELLABLE", message="Already done.")

    monkeypatch.setattr("api.routes.fhir.cancel_fhir_import", conflict)
    res = client.post("/fhir/cancel", json={"job_id": 1})
    assert res.status_code == 409
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_CANCELLABLE"


# --- fhir/discard ---


def test_fhir_discard_missing_fields_returns_422(client):
    res = client.post("/fhir/discard", json={})
    assert res.status_code == 422


def test_fhir_discard_contract_violated_returns_500(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.discard_fhir_import",
        lambda cmd, **kwargs: {"wrong_field": "oops"},
    )
    res = client.post("/fhir/discard", json={"job_id": 1})
    assert res.status_code == 500
    assert res.get_json()["error"] == "RESPONSE_CONTRACT_VIOLATED"


def test_fhir_discard_returns_200(client, monkeypatch):
    monkeypatch.setattr(
        "api.routes.fhir.discard_fhir_import",
        lambda cmd, **kwargs: {"status": "discarded"},
    )
    res = client.post("/fhir/discard", json={"job_id": 1})
    assert res.status_code == 200
    assert res.get_json() == {"status": "discarded"}


def test_fhir_discard_not_discardable_returns_409(client, monkeypatch):
    def conflict(cmd, **kwargs):
        raise InvalidState(code="FHIR_IMPORT_NOT_DISCARDABLE", message="Still importing.")

    monkeypatch.setattr("api.routes.fhir.discard_fhir_import", conflict)
    res = client.post("/fhir/discard", json={"job_id": 1})
    assert res.status_code == 409
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_DISCARDABLE"
