# orchestrator/tests/unit/domain/test_fhir_query_model.py
import pytest
from domain.models.fhir_query import FhirQuery
from pydantic import ValidationError


def valid_query(**overrides):
    query = {
        "key": "all_document_bundles",
        "name": "All document bundles",
        "description": "Document bundles within the requested period.",
        "source": "fhir_html",
        "resource_type": "Bundle",
        "date_param": "timestamp",
        "search_params": [{"name": "type", "value": "document"}],
    }
    query.update(overrides)
    return query


def test_valid_query_is_parsed_and_dumps_to_the_same_structure():
    query = FhirQuery.model_validate(valid_query())

    assert query.key == "all_document_bundles"
    assert query.source == "fhir_html"
    assert query.model_dump() == valid_query()


def test_misspelled_field_is_rejected_instead_of_ignored():
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(descripton="typo"))


@pytest.mark.parametrize("key", ["", "All Docs", "with-dash", "UPPER"])
def test_key_must_be_lowercase_letters_digits_and_underscores(key):
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(key=key))


def test_unknown_source_is_rejected():
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(source="fhir_xml"))


@pytest.mark.parametrize("field", ["name", "description", "resource_type", "date_param"])
def test_text_fields_must_not_be_empty(field):
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(**{field: ""}))
