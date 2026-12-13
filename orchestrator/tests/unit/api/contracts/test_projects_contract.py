# orchestrator/tests/unit/api/contracts/test_projects_contract.py
import pytest
from api.contracts.projects import (
    CreateProjectRequest,
    DiscardProjectRequest,
    ProjectExistsRequest,
    ProjectLinksRequest,
    UploadTasksRequest,
)
from pydantic import ValidationError

# --- requests that describe a project ---


def valid_project(**overrides):
    payload = {"title": "my_project", "questions": ["Q1"], "labels": ["L1"]}
    payload.update(overrides)
    return payload


@pytest.mark.parametrize("contract", [CreateProjectRequest, ProjectLinksRequest])
def test_project_description_valid_request_is_accepted(contract):
    req = contract.model_validate(valid_project())

    assert req.title == "my_project"
    assert req.questions == ["Q1"]
    assert req.labels == ["L1"]


@pytest.mark.parametrize("contract", [CreateProjectRequest, ProjectLinksRequest])
@pytest.mark.parametrize("field", ["title", "questions", "labels"])
def test_project_description_required_fields_are_required(contract, field):
    payload = valid_project()
    del payload[field]

    with pytest.raises(ValidationError):
        contract.model_validate(payload)


@pytest.mark.parametrize("contract", [CreateProjectRequest, ProjectLinksRequest])
@pytest.mark.parametrize(
    "overrides",
    [{"title": "ab"}, {"title": ""}, {"questions": []}, {"labels": []}],
)
def test_project_description_invalid_values_are_rejected(contract, overrides):
    with pytest.raises(ValidationError):
        contract.model_validate(valid_project(**overrides))


# --- requests that only carry a project name ---

PROJECT_NAME_REQUESTS = [DiscardProjectRequest, UploadTasksRequest, ProjectExistsRequest]


@pytest.mark.parametrize("contract", PROJECT_NAME_REQUESTS)
def test_project_name_requests_accept_a_project(contract):
    assert contract.model_validate({"project": "my_project"}).project == "my_project"


@pytest.mark.parametrize("contract", PROJECT_NAME_REQUESTS)
@pytest.mark.parametrize("value", ["", "ab"])
def test_project_name_requests_reject_short_names(contract, value):
    with pytest.raises(ValidationError):
        contract.model_validate({"project": value})


@pytest.mark.parametrize("contract", PROJECT_NAME_REQUESTS)
def test_project_name_requests_require_a_project(contract):
    with pytest.raises(ValidationError):
        contract.model_validate({})
