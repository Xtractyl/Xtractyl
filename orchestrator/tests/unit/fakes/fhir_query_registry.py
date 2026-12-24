# orchestrator/tests/unit/fakes/fhir_query_registry.py
from domain.models.fhir_query import FhirQuery
from infrastructure.interfaces.fhir_query_registry import FhirQueryRegistryInterface


def make_query(**overrides):
    values = {
        "key": "all_document_bundles",
        "name": "All document bundles in period",
        "description": "FHIR document bundles whose timestamp lies in the requested period.",
        "source": "fhir_html",
        "resource_type": "Bundle",
        "search_params": [
            {"name": "type", "value": "document"},
            {"name": "timestamp", "value": "ge{date_from}"},
            {"name": "timestamp", "value": "lt{date_to_exclusive}"},
        ],
    }
    values.update(overrides)
    return FhirQuery.model_validate(values)


class FakeFhirQueryRegistry(FhirQueryRegistryInterface):
    def __init__(self, queries=None):
        self._queries = {query.key: query for query in (queries or [])}

    def list_queries(self):
        return list(self._queries.values())

    def get_query(self, key):
        return self._queries.get(key)
