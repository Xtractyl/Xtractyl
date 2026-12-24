# orchestrator/tests/unit/infrastructure/test_json_fhir_query_registry.py
import json
from pathlib import Path

import pytest
from infrastructure.registry.json_fhir_query_registry import (
    FhirQueryFileError,
    JsonFhirQueryRegistry,
)

SHIPPED_QUERY_FILE = Path(__file__).resolve().parents[3] / "config" / "fhir_queries.json"


def query_entry(**overrides):
    entry = {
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
    entry.update(overrides)
    return entry


def write_query_file(tmp_path, content):
    path = tmp_path / "fhir_queries.json"
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return path


def test_lists_queries_in_file_order_and_finds_them_by_key(tmp_path):
    path = write_query_file(
        tmp_path,
        {"queries": [query_entry(key="first"), query_entry(key="second", name="Second")]},
    )

    registry = JsonFhirQueryRegistry(path)

    assert [query.key for query in registry.list_queries()] == ["first", "second"]
    assert registry.get_query("second").name == "Second"


def test_unknown_key_returns_none(tmp_path):
    registry = JsonFhirQueryRegistry(write_query_file(tmp_path, {"queries": [query_entry()]}))

    assert registry.get_query("does_not_exist") is None


def test_shipped_query_file_is_valid():
    registry = JsonFhirQueryRegistry(SHIPPED_QUERY_FILE)

    assert registry.get_query("all_document_bundles").source == "fhir_html"


def test_missing_file_is_reported(tmp_path):
    with pytest.raises(FhirQueryFileError, match="cannot read"):
        JsonFhirQueryRegistry(tmp_path / "missing.json")


def test_invalid_json_is_reported(tmp_path):
    with pytest.raises(FhirQueryFileError, match="cannot read"):
        JsonFhirQueryRegistry(write_query_file(tmp_path, "{ not json"))


def test_duplicate_keys_are_rejected(tmp_path):
    path = write_query_file(tmp_path, {"queries": [query_entry(), query_entry()]})

    with pytest.raises(FhirQueryFileError, match="duplicate"):
        JsonFhirQueryRegistry(path)


def test_file_without_queries_is_rejected(tmp_path):
    with pytest.raises(FhirQueryFileError, match="invalid"):
        JsonFhirQueryRegistry(write_query_file(tmp_path, {"queries": []}))


def test_invalid_query_is_rejected(tmp_path):
    path = write_query_file(tmp_path, {"queries": [query_entry(source="fhir_xml")]})

    with pytest.raises(FhirQueryFileError, match="invalid"):
        JsonFhirQueryRegistry(path)


def test_unknown_field_in_the_file_is_rejected(tmp_path):
    path = write_query_file(tmp_path, {"queries": [query_entry()], "qeuries": []})

    with pytest.raises(FhirQueryFileError, match="invalid"):
        JsonFhirQueryRegistry(path)
