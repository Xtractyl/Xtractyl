# worker_fhir/infrastructure/interfaces/orchestrator.py
from __future__ import annotations

from abc import ABC, abstractmethod


class OrchestratorInterface(ABC):
    @abstractmethod
    def send_plan_failed(self, job_id: int, error: str) -> None:
        """Reports that no plan could be made. Never raises, a report that cannot be delivered
        is only logged."""

    @abstractmethod
    def send_plan(
        self, job_id: int, candidates_found: int, sampling_seed: str | None, identifiers: list[str]
    ) -> bool:
        """Reports the plan. Returns the answer of the orchestrator whether to go on. Raises
        ExternalServiceError if the orchestrator cannot be reached or rejects the report."""

    @abstractmethod
    def send_file(
        self, job_id: int, identifier: str, html_key: str, html_hash: str, fhir_json_key: str
    ) -> bool:
        """Reports a document that is stored. Returns the answer of the orchestrator whether
        to go on with the next one. Raises ExternalServiceError if the orchestrator cannot be
        reached or rejects the report."""

    @abstractmethod
    def send_file_failed(self, job_id: int, identifier: str, error: str) -> None:
        """Reports that a document could not be imported. Never raises, a report that cannot be
        delivered is only logged."""
