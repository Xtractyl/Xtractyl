# orchestrator/infrastructure/interfaces/queue.py
from abc import ABC, abstractmethod


class ConversionQueueInterface(ABC):
    @abstractmethod
    def push_conversion_job(
        self,
        job_id: int,
        project: str,
        pdf_keys: list[str],
    ) -> None: ...


class FhirBundleImportQueueInterface(ABC):
    @abstractmethod
    def push_fhir_bundle_import_job(
        self,
        job_id: int,
        project: str,
        date_from: str,
        date_to: str,
        max_sample_size: int,
        min_sample_size: int,
        query: dict,
    ) -> None: ...


class PrelabelQueueInterface(ABC):
    @abstractmethod
    def push_prelabel_job(self, payload: dict) -> None: ...
