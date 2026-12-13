# orchestrator/tests/unit/api/contracts/test_fhir_contract.py
from datetime import date

import pytest
from api.contracts.fhir import FhirBundleImportRequest
from pydantic import ValidationError


def valid_payload(**overrides):
    payload = {
        "project": "my_project",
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


@pytest.mark.parametrize("field", ["project", "date_from", "date_to", "max_sample_size"])
def test_required_fields_are_required(field):
    payload = valid_payload()
    del payload[field]

    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(payload)


@pytest.mark.parametrize("name", ["ab", "has space", "with-dash", ""])
def test_invalid_project_names_are_rejected(name):
    with pytest.raises(ValidationError):
        FhirBundleImportRequest.model_validate(valid_payload(project=name))


def test_project_name_is_trimmed():
    req = FhirBundleImportRequest.model_validate(valid_payload(project="  my_project  "))

    assert req.project == "my_project"
