# worker_fhir/infrastructure/interfaces/fhir_server.py
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator


class FhirServerInterface(ABC):
    @abstractmethod
    def search(self, resource_type: str, params: list[tuple[str, str]]) -> Iterator[dict]:
        """Every resource that matches the search, page by page.

        Raises ExternalServiceError if the server cannot be reached or does not answer as
        expected.
        """
