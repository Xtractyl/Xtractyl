# worker_fhir/infrastructure/interfaces/storage.py
from __future__ import annotations

from abc import ABC, abstractmethod


class StorageInterface(ABC):
    @abstractmethod
    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        """Writes the object to the bucket. An existing object is replaced.
        Raises ExternalServiceError if it could not be written."""
