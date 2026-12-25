# worker_fhir/domain/import_documents.py
from __future__ import annotations

from contracts.jobs import JobPayload

from domain.errors import DomainError


def import_documents(job: JobPayload) -> None:
    # Placeholder until the import is built (sampling, HAPI client, HTML builder).
    raise DomainError(
        code="NOT_IMPLEMENTED",
        message="The FHIR import is not implemented yet.",
    )
