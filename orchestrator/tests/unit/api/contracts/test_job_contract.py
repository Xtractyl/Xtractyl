# orchestrator/tests/unit/api/contracts/test_jobs_contract.py
import pytest
from api.contracts.jobs import (
    EnqueueJobRequest,
    JobFailedRequest,
    JobStatusRequest,
    TaskResultRequest,
)
from pydantic import ValidationError

# --- JobStatusRequest / JobFailedRequest ---


@pytest.mark.parametrize("contract", [JobStatusRequest, JobFailedRequest])
def test_job_id_must_not_be_empty(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({"job_id": ""})


@pytest.mark.parametrize("contract", [JobStatusRequest, JobFailedRequest])
def test_job_id_is_required(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({})


def test_job_failed_error_is_optional():
    assert JobFailedRequest.model_validate({"job_id": "1"}).error is None


# --- EnqueueJobRequest ---


def valid_enqueue(**overrides):
    payload = {"project_name": "test", "model": "llama3.1:8b", "system_prompt": "do it"}
    payload.update(overrides)
    return payload


def test_enqueue_valid_request_is_accepted():
    req = EnqueueJobRequest.model_validate(valid_enqueue())

    assert req.project_name == "test"
    assert req.model == "llama3.1:8b"


@pytest.mark.parametrize("field", ["project_name", "model", "system_prompt"])
def test_enqueue_required_fields_are_required(field):
    payload = valid_enqueue()
    del payload[field]

    with pytest.raises(ValidationError):
        EnqueueJobRequest.model_validate(payload)


@pytest.mark.parametrize(
    "overrides",
    [{"project_name": "ab"}, {"project_name": ""}, {"model": ""}, {"system_prompt": ""}],
)
def test_enqueue_invalid_values_are_rejected(overrides):
    with pytest.raises(ValidationError):
        EnqueueJobRequest.model_validate(valid_enqueue(**overrides))


# --- TaskResultRequest ---


def valid_task_result(**overrides):
    payload = {"job_id": "1", "task_id": 7, "filename": "a.html", "success": True}
    payload.update(overrides)
    return payload


def test_task_result_minimal_request_is_accepted():
    req = TaskResultRequest.model_validate(valid_task_result())

    assert req.error is None
    assert req.result is None


@pytest.mark.parametrize("field", ["job_id", "task_id", "filename", "success"])
def test_task_result_required_fields_are_required(field):
    payload = valid_task_result()
    del payload[field]

    with pytest.raises(ValidationError):
        TaskResultRequest.model_validate(payload)


@pytest.mark.parametrize("overrides", [{"job_id": ""}, {"filename": ""}])
def test_task_result_empty_strings_are_rejected(overrides):
    with pytest.raises(ValidationError):
        TaskResultRequest.model_validate(valid_task_result(**overrides))
