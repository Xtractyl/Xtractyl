# orchestrator/tests/unit/api/contracts/test_conversion_contract.py
import pytest
from api.contracts.conversion import (
    CancelConversionRequest,
    ConversionCallbackRequest,
    ConversionCallbackResponse,
    ConvertRequest,
    DiscardConversionRequest,
    PrepareConversionRequest,
)
from pydantic import ValidationError

# --- PrepareConversionRequest ---


def valid_prepare(**overrides):
    payload = {"project": "my_project", "filenames": ["a.pdf", "b.pdf"]}
    payload.update(overrides)
    return payload


def test_prepare_valid_request_is_accepted():
    req = PrepareConversionRequest.model_validate(valid_prepare())

    assert req.project == "my_project"
    assert req.filenames == ["a.pdf", "b.pdf"]


@pytest.mark.parametrize("field", ["project", "filenames"])
def test_prepare_required_fields_are_required(field):
    payload = valid_prepare()
    del payload[field]

    with pytest.raises(ValidationError):
        PrepareConversionRequest.model_validate(payload)


@pytest.mark.parametrize("name", ["ab", "  a  ", "has space", "with-dash", ""])
def test_prepare_invalid_project_names_are_rejected(name):
    with pytest.raises(ValidationError):
        PrepareConversionRequest.model_validate(valid_prepare(project=name))


def test_prepare_project_name_is_trimmed():
    req = PrepareConversionRequest.model_validate(valid_prepare(project="  my_project  "))

    assert req.project == "my_project"


@pytest.mark.parametrize(
    "filenames",
    [[], [""], ["dir/a.pdf"], ["a.pdf", "a.pdf"]],
    ids=["empty_list", "empty_name", "slash_in_name", "duplicate_names"],
)
def test_prepare_invalid_filenames_are_rejected(filenames):
    with pytest.raises(ValidationError):
        PrepareConversionRequest.model_validate(valid_prepare(filenames=filenames))


# --- requests that only carry a job id ---


@pytest.mark.parametrize(
    "contract", [ConvertRequest, CancelConversionRequest, DiscardConversionRequest]
)
def test_job_id_requests_accept_a_job_id(contract):
    assert contract.model_validate({"job_id": 1}).job_id == 1


@pytest.mark.parametrize(
    "contract", [ConvertRequest, CancelConversionRequest, DiscardConversionRequest]
)
def test_job_id_requests_require_a_job_id(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({})


# --- ConversionCallbackRequest ---


def valid_callback(**overrides):
    payload = {"job_id": 1, "filename": "a.pdf", "html_key": "k", "success": True}
    payload.update(overrides)
    return payload


def test_callback_optional_fields_default_to_none():
    req = ConversionCallbackRequest.model_validate(valid_callback())

    assert req.error is None
    assert req.pdf_hash is None
    assert req.html_hash is None


@pytest.mark.parametrize("field", ["job_id", "filename", "html_key", "success"])
def test_callback_required_fields_are_required(field):
    payload = valid_callback()
    del payload[field]

    with pytest.raises(ValidationError):
        ConversionCallbackRequest.model_validate(payload)


def test_callback_response_is_serialized_with_continue_key():
    response = ConversionCallbackResponse.model_validate({"status": "ok", "continue": False})

    assert response.model_dump(by_alias=True) == {"status": "ok", "continue": False}


def test_callback_response_requires_continue():
    with pytest.raises(ValidationError):
        ConversionCallbackResponse.model_validate({"status": "ok"})
