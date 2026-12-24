# orchestrator/infrastructure/registry/json_fhir_query_registry.py
import json
from pathlib import Path

from domain.models.fhir_query import FhirQuery
from infrastructure.interfaces.fhir_query_registry import FhirQueryRegistryInterface
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class FhirQueryFileError(ValueError):
    """The query file cannot be read or does not describe valid queries."""


class _QueryFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    queries: list[FhirQuery] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_unique_keys(self):
        seen = set()
        for query in self.queries:
            if query.key in seen:
                raise ValueError(f"duplicate query key: {query.key}")
            seen.add(query.key)
        return self


class JsonFhirQueryRegistry(FhirQueryRegistryInterface):
    """Holds the queries of a JSON file in memory.

    The file is read and validated once, when the registry is created, so an invalid file
    stops the orchestrator at startup instead of failing during an import.
    """

    def __init__(self, path):
        self._queries = self._load(Path(path))
        self._by_key = {query.key: query for query in self._queries}

    @staticmethod
    def _load(path: Path) -> list[FhirQuery]:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise FhirQueryFileError(f"cannot read FHIR query file {path}: {e}") from e
        try:
            return _QueryFile.model_validate(raw).queries
        except ValidationError as e:
            raise FhirQueryFileError(f"invalid FHIR query file {path}: {e}") from e

    def list_queries(self) -> list[FhirQuery]:
        return list(self._queries)

    def get_query(self, key: str) -> FhirQuery | None:
        return self._by_key.get(key)
