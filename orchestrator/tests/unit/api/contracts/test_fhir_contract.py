# orchestrator/tests/unit/api/contracts/test_fhir_contract.py
from datetime import date

import pytest
from api.contracts.fhir import (
    CancelFhirImportRequest,
    CancelFhirImportResponse,
    DiscardFhirImportRequest,
    DiscardFhirImportResponse,
    FhirBundleImportRequest,
    FhirImportStatusResponse,
    FhirPlanCallbackRequest,
    FhirPlanCallbackResponse,
    FhirQueryListResponse,
)
from pydantic import ValidationError


def valid_payload(**overrides):
    payload = {
        "project": "my_project",
        "query_key": "all_document_bundles",
        "date_from": "2018-01-01",
        "date_to": "2018-12-31",
        "max_sample_size": 50,
    }
    payload.update(overrides)
    return payload


def test_valid_request_parses_dates_and_defaults_min_sample_size_to_one():
    req = FhirBundleImportRequest.model_validate(valid_payload())

    assert req.date_from == date(2018, 1, 1)
    assert req.date_to == date(2018, 12, 31)
    assert req.max_sample_size == 50
    assert req.min_sample_size == 1
    assert req.query_key == "all_document_bundles"


def test_single_day_window_is_allowed():
    req = FhirBundleImportRequest.model_validate(
        valid_payload(date_from="2018-05-01", date_to="2018-05-01")
    )

    assert req.date_from == req.date_to


def test_date_from_after_date_to_is_rejected():
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(
            valid_payload(date_from="2019-01-01", date_to="2018-12-31")
        )


def test_invalid_date_string_is_rejected():
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(date_from="01.01.2018"))


@pytest.mark.parametrize("value", [0, -1])
def test_max_sample_size_must_be_positive(value):
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(max_sample_size=value))


@pytest.mark.parametrize("value", [0, -1])
def test_min_sample_size_must_be_positive(value):
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(min_sample_size=value))


def test_min_sample_size_above_max_sample_size_is_rejected():
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(
            valid_payload(max_sample_size=100, min_sample_size=101)
        )


def test_min_sample_size_equal_to_max_sample_size_is_allowed():
    req = FhirBundleImportRequest.model_validate(
        valid_payload(max_sample_size=100, min_sample_size=100)
    )

    assert req.min_sample_size == req.max_sample_size == 100


@pytest.mark.parametrize(
    "field", ["project", "query_key", "date_from", "date_to", "max_sample_size"]
)
def test_required_fields_are_required(field):
    payload = valid_payload()
    del payload[field]

    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(payload)


def test_empty_query_key_is_rejected():
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(query_key=""))


@pytest.mark.parametrize("name", ["ab", "has space", "with-dash", ""])
def test_invalid_project_names_are_rejected(name):
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(project=name))


def test_project_name_is_trimmed():
    req = FhirBundleImportRequest.model_validate(valid_payload(project="  my_project  "))

    assert req.project == "my_project"


# --- FhirQueryListResponse / FhirImportStatusResponse ---


def test_query_list_response_exposes_only_the_summary_of_a_query():
    full_query = {
        "key": "all_document_bundles",
        "name": "All document bundles",
        "description": "Document bundles within the requested period.",
        "source": "fhir_html",
        "resource_type": "Bundle",
        "search_params": [{"name": "type", "value": "document"}],
    }

    res = FhirQueryListResponse.model_validate({"queries": [full_query]})

    assert res.model_dump() == {
        "queries": [
            {
                "key": "all_document_bundles",
                "name": "All document bundles",
                "description": "Document bundles within the requested period.",
                "source": "fhir_html",
            }
        ]
    }


def test_status_response_requires_the_query_key():
    payload = {"job_id": 1, "status": "planning", "imported_files": 0}

    with pytest.raises(ValidationError):
        FhirImportStatusResponse.model_validate(payload)

    res = FhirImportStatusResponse.model_validate({**payload, "query_key": "all_document_bundles"})
    assert res.query_key == "all_document_bundles"


# --- FhirPlanCallbackRequest ---


def valid_plan(**overrides):
    payload = {
        "job_id": 1,
        "success": True,
        "candidates_found": 3,
        "sampling_seed": "42",
        "identifiers": ["id-1", "id-2"],
    }
    payload.update(overrides)
    return payload


def test_plan_valid_request_is_accepted():
    req = FhirPlanCallbackRequest.model_validate(valid_plan())

    assert req.candidates_found == 3
    assert req.identifiers == ["id-1", "id-2"]


def test_plan_failure_report_needs_no_plan_data():
    req = FhirPlanCallbackRequest.model_validate(
        {"job_id": 1, "success": False, "error": "HAPI unreachable"}
    )

    assert req.candidates_found is None
    assert req.sampling_seed is None
    assert req.identifiers == []


@pytest.mark.parametrize("field", ["job_id", "success"])
def test_plan_required_fields_are_required(field):
    payload = valid_plan()
    del payload[field]

    with pytest.raises(ValidationError):
        FhirPlanCallbackRequest.model_validate(payload)


def test_plan_successful_plan_requires_candidates_found():
    payload = valid_plan()
    del payload["candidates_found"]

    with pytest.raises(ValidationError):
        FhirPlanCallbackRequest.model_validate(payload)


def test_plan_negative_candidates_found_is_rejected():
    with pytest.raises(ValidationError):
        FhirPlanCallbackRequest.model_validate(valid_plan(candidates_found=-1, identifiers=[]))


def test_plan_more_identifiers_than_candidates_is_rejected():
    with pytest.raises(ValidationError):
        FhirPlanCallbackRequest.model_validate(valid_plan(candidates_found=1))


@pytest.mark.parametrize(
    "identifiers",
    [[""], ["dir/id"], ["id-1", "id-1"]],
    ids=["empty_identifier", "slash_in_identifier", "duplicate_identifiers"],
)
def test_plan_invalid_identifiers_are_rejected(identifiers):
    with pytest.raises(ValidationError):
        FhirPlanCallbackRequest.model_validate(valid_plan(identifiers=identifiers))


def test_plan_response_is_serialized_with_continue_key():
    response = FhirPlanCallbackResponse.model_validate({"status": "ok", "continue": False})

    assert response.model_dump(by_alias=True) == {"status": "ok", "continue": False}


# --- cancel and discard ---


@pytest.mark.parametrize("contract", [CancelFhirImportRequest, DiscardFhirImportRequest])
def test_job_id_requests_accept_a_job_id(contract):
    assert contract.model_validate({"job_id": 1}).job_id == 1


@pytest.mark.parametrize("contract", [CancelFhirImportRequest, DiscardFhirImportRequest])
def test_job_id_requests_require_a_job_id(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({})


@pytest.mark.parametrize("contract", [CancelFhirImportRequest, DiscardFhirImportRequest])
def test_job_id_requests_reject_a_non_integer_job_id(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({"job_id": "abc"})


def test_cancel_response_requires_job_id_and_status():
    assert CancelFhirImportResponse.model_validate(
        {"job_id": 1, "status": "cancelled"}
    ).model_dump() == {"job_id": 1, "status": "cancelled"}
    with pytest.raises(ValidationError):
        CancelFhirImportResponse.model_validate({"status": "cancelled"})


def test_discard_response_requires_status():
    assert DiscardFhirImportResponse.model_validate({"status": "discarded"}).status == "discarded"
    with pytest.raises(ValidationError):
        DiscardFhirImportResponse.model_validate({})
