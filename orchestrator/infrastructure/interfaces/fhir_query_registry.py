# orchestrator/infrastructure/interfaces/fhir_query_registry.py
from abc import ABC, abstractmethod

from domain.models.fhir_query import FhirQuery


class FhirQueryRegistryInterface(ABC):
    @abstractmethod
    def list_queries(self) -> list[FhirQuery]: ...

    @abstractmethod
    def get_query(self, key: str) -> FhirQuery | None: ...
