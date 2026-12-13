# orchestrator/tests/unit/api/contracts/test_results_contract.py
import pytest
from api.contracts.results import GetResultsTableRequest
from pydantic import ValidationError


def test_results_table_valid_request_is_accepted():
    assert GetResultsTableRequest.model_validate({"project_name": "test"}).project_name == "test"


@pytest.mark.parametrize("value", ["", "ab"])
def test_results_table_project_name_must_have_three_characters(value):
    with pytest.raises(ValidationError):
        GetResultsTableRequest.model_validate({"project_name": value})


def test_results_table_project_name_is_required():
    with pytest.raises(ValidationError):
        GetResultsTableRequest.model_validate({})
