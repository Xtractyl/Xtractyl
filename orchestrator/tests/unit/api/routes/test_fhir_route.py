# orchestrator/tests/unit/api/routes/test_fhir_route.py
import pytest
from app import create_app
from domain.errors import ExternalServiceError, NotFound


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


VALID_BODY = {
    "project": "my_project",
    "date_from": "2018-01-01",
    "date_to": "2018-12-31",
    "max_sample_size": 50,
}


# --- fhir/import/bundles ---


def test_fhir_import_bundles_missing_fields_returns_422(client):
    res = client.post("/fhir/import/bundles", json={})
    assert res.status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"date_from": "2019-01-01", "date_to": "2018-12-31"},
        {"date_from": "01.01.2018"},
        {"max_sample_size": 0},
        {"max_sample_size": -1},
        {"min_sample_size": 0},
        {"min_sample_size": -1},
        {"max_sample_size": 10, "min_sample_size": 11},
        {"project": "ab"},
        {"project": "has space"},
        {"project": "with-dash"},
        {"project": ""},
    ],
)
def test_fhir_import_bundles_invalid_payload_returns_422(client, overrides):
    res = client.post("/fhir/import/bundles", json={**VALID_BODY, **overrides})
    assert res.status_code == 422


def test_fhir_import_bundles_max_sample_size_is_required(client):
    body = {k: v for k, v in VALID_BODY.items() if k != "max_sample_size"}
    res = client.post("/fhir/import/bundles", json=body)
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


def test_fhir_import_bundles_edge_values_are_accepted(client, monkeypatch):
    seen = {}

    def fake_start(cmd, **kwargs):
        seen["cmd"] = cmd
        return {"job_id": 1, "status": "planning"}

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", fake_start)
    res = client.post(
        "/fhir/import/bundles",
        json={
            **VALID_BODY,
            "project": "  my_project  ",
            "date_from": "2018-05-01",
            "date_to": "2018-05-01",
            "max_sample_size": 100,
            "min_sample_size": 100,
        },
    )
    assert res.status_code == 200
    cmd = seen["cmd"]
    assert cmd.project == "my_project"
    assert cmd.date_from == cmd.date_to
    assert cmd.min_sample_size == cmd.max_sample_size == 100


def test_fhir_import_bundles_queue_failure_returns_502(client, monkeypatch):
    def fail(cmd, **kwargs):
        raise ExternalServiceError(code="REDIS_UNAVAILABLE", message="Could not push job.")

    monkeypatch.setattr("api.routes.fhir.start_fhir_bundle_import", fail)
    res = client.post("/fhir/import/bundles", json=VALID_BODY)
    assert res.status_code == 502
    assert res.get_json()["error"] == "REDIS_UNAVAILABLE"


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
    assert data["total_files"] is None


def test_fhir_status_unknown_job_returns_404(client, monkeypatch):
    def not_found(cmd, **kwargs):
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")

    monkeypatch.setattr("api.routes.fhir.get_fhir_import_status", not_found)
    res = client.get("/fhir/status/99")
    assert res.status_code == 404
    assert res.get_json()["error"] == "FHIR_IMPORT_NOT_FOUND"
