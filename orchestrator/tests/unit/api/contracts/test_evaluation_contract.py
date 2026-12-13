# orchestrator/tests/unit/api/contracts/test_evaluation_contract.py
import pytest
from api.contracts.evaluation import (
    EvaluateProjectsRequest,
    ListGroundtruthProjectsForComparisonRequest,
    SaveAsGtSetRequest,
)
from pydantic import ValidationError

# --- EvaluateProjectsRequest ---


def test_evaluate_valid_request_is_accepted():
    req = EvaluateProjectsRequest.model_validate(
        {"groundtruth_project": "gtA", "comparison_project": "cmp"}
    )

    assert req.groundtruth_project == "gtA"
    assert req.comparison_project == "cmp"


@pytest.mark.parametrize("field", ["groundtruth_project", "comparison_project"])
def test_evaluate_required_fields_are_required(field):
    payload = {"groundtruth_project": "gtA", "comparison_project": "cmp"}
    del payload[field]

    with pytest.raises(ValidationError):
        EvaluateProjectsRequest.model_validate(payload)


@pytest.mark.parametrize("field", ["groundtruth_project", "comparison_project"])
@pytest.mark.parametrize("value", ["", "ab"])
def test_evaluate_project_names_must_have_three_characters(field, value):
    payload = {"groundtruth_project": "gtA", "comparison_project": "cmp"}
    payload[field] = value

    with pytest.raises(ValidationError):
        EvaluateProjectsRequest.model_validate(payload)


# --- SaveAsGtSetRequest ---


@pytest.mark.parametrize("scope", ["internal", "external"])
def test_save_as_gt_set_accepts_known_scopes(scope):
    req = SaveAsGtSetRequest.model_validate({"source_project": "my_project", "scope": scope})

    assert req.scope == scope


@pytest.mark.parametrize("value", ["", "ab"])
def test_save_as_gt_set_source_project_must_have_three_characters(value):
    with pytest.raises(ValidationError):
        SaveAsGtSetRequest.model_validate({"source_project": value, "scope": "external"})


def test_save_as_gt_set_unknown_scope_is_rejected():
    with pytest.raises(ValidationError):
        SaveAsGtSetRequest.model_validate({"source_project": "my_project", "scope": "other"})


@pytest.mark.parametrize("field", ["source_project", "scope"])
def test_save_as_gt_set_required_fields_are_required(field):
    payload = {"source_project": "my_project", "scope": "external"}
    del payload[field]

    with pytest.raises(ValidationError):
        SaveAsGtSetRequest.model_validate(payload)


# --- ListGroundtruthProjectsForComparisonRequest ---


@pytest.mark.parametrize("value", ["", "ab"])
def test_list_groundtruth_comparison_project_must_have_three_characters(value):
    with pytest.raises(ValidationError):
        ListGroundtruthProjectsForComparisonRequest.model_validate({"comparison_project": value})
