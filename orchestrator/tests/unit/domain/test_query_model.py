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
        "search_params": [
            {"name": "timestamp", "value": "ge{date_from}"},
            {"name": "timestamp", "value": "lt{date_to_exclusive}"},
        ],
    }
    query.update(overrides)
    return query


def test_valid_query_is_parsed_and_dumps_to_the_same_structure():
    query = FhirQuery.model_validate(valid_query())

    assert query.key == "all_document_bundles"
    assert query.source == "fhir_html"
    assert query.model_dump() == valid_query()


def test_search_param_without_placeholder_is_allowed():
    params = valid_query()["search_params"] + [{"name": "type", "value": "document"}]

    query = FhirQuery.model_validate(valid_query(search_params=params))

    assert len(query.search_params) == 3


def test_unknown_placeholder_is_rejected():
    params = [
        {"name": "timestamp", "value": "ge{date_from}"},
        {"name": "timestamp", "value": "lt{date_to_exclusive}"},
        {"name": "patient", "value": "{patient_id}"},
    ]

    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(search_params=params))


@pytest.mark.parametrize("value", ["ge{date_from", "ge date_from}", "{}"])
def test_malformed_placeholder_is_rejected(value):
    params = [
        {"name": "timestamp", "value": value},
        {"name": "timestamp", "value": "lt{date_to_exclusive}"},
    ]

    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(search_params=params))


@pytest.mark.parametrize(
    "params",
    [
        [],
        [{"name": "timestamp", "value": "ge{date_from}"}],
        [{"name": "timestamp", "value": "lt{date_to_exclusive}"}],
        [{"name": "type", "value": "document"}],
    ],
)
def test_query_must_use_both_ends_of_the_requested_period(params):
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(search_params=params))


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


@pytest.mark.parametrize("field", ["name", "description", "resource_type"])
def test_text_fields_must_not_be_empty(field):
    with pytest.raises(ValidationError):
        FhirQuery.model_validate(valid_query(**{field: ""}))
