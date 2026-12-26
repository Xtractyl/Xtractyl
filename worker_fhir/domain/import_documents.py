# worker_fhir/domain/import_documents.py
from __future__ import annotations

import hashlib
import json

from contracts.jobs import JobPayload
from infrastructure.interfaces.fhir_server import FhirServerInterface
from infrastructure.interfaces.orchestrator import OrchestratorInterface
from infrastructure.interfaces.storage import StorageInterface
from utils.logging_utils import dev_logger, safe_logger

from domain.errors import DomainError
from domain.html_builder import build_html
from domain.identifiers import extract_identifier, map_file_identifiers
from domain.queries import build_search_params
from domain.sampling import draw_sample


def import_documents(
    job: JobPayload,
    orchestrator: OrchestratorInterface,
    fhir_server: FhirServerInterface,
    storage: StorageInterface,
) -> None:
    """Plans the import, then imports the planned documents one by one.

    An error while planning is raised (the caller reports that no plan could be made). Once the
    plan is accepted, an error fails the document it happened in and ends the import: the
    orchestrator is told which document, nothing is imported partially.
    """
    params = build_search_params(job.query.search_params, job.date_from, job.date_to)

    # The server cannot be asked for less than whole documents, so every page is read in full
    # but only the identifiers are kept.
    values = [
        extract_identifier(bundle) for bundle in fhir_server.search(job.query.resource_type, params)
    ]
    originals = map_file_identifiers(values)
    selected, seed = draw_sample(list(originals), job.max_sample_size)
    safe_logger.info(
        "plan_ready | job_id=%s | candidates=%s | planned=%s",
        job.job_id,
        len(originals),
        len(selected),
    )
    if not orchestrator.send_plan(job.job_id, len(originals), seed, selected):
        safe_logger.info("import_stopped | job_id=%s | after=plan", job.job_id)
        return

    for file_identifier in selected:
        try:
            html_key, html_hash, fhir_json_key = _store_document(
                job, file_identifier, originals[file_identifier], params, fhir_server, storage
            )
        except DomainError as e:
            safe_logger.error("document_failed | job_id=%s", job.job_id, extra={"code": e.code})
            if dev_logger:
                dev_logger.exception(
                    "document_failed_dev | job_id=%s | identifier=%s",
                    job.job_id,
                    file_identifier,
                    extra={"code": e.code, "meta": e.meta},
                )
            orchestrator.send_file_failed(job.job_id, file_identifier, str(e))
            return
        except Exception:
            safe_logger.error(
                "document_failed | job_id=%s", job.job_id, extra={"code": "INTERNAL_ERROR"}
            )
            if dev_logger:
                dev_logger.exception(
                    "document_failed_dev | job_id=%s | identifier=%s", job.job_id, file_identifier
                )
            orchestrator.send_file_failed(
                job.job_id, file_identifier, "[INTERNAL_ERROR] Unexpected error in the worker."
            )
            return
        # Reported only after both files are stored, so a reported document always exists.
        if not orchestrator.send_file(
            job.job_id, file_identifier, html_key, html_hash, fhir_json_key
        ):
            safe_logger.info("import_stopped | job_id=%s | after=%s", job.job_id, "document")
            return
    safe_logger.info("import_finished | job_id=%s | documents=%s", job.job_id, len(selected))


def _store_document(
    job: JobPayload,
    file_identifier: str,
    original_identifier: str,
    params: list[tuple[str, str]],
    fhir_server: FhirServerInterface,
    storage: StorageInterface,
) -> tuple[str, str, str]:
    """Loads one document, stores its raw JSON and its HTML. Returns html_key, html_hash and
    fhir_json_key."""
    bundle = _load_document(job, original_identifier, params, fhir_server)
    # Built first: a document that cannot be built leaves nothing behind in the storage.
    html = build_html(bundle).encode("utf-8")

    fhir_json_key = f"{job.project}/fhir/{file_identifier}.json"
    storage.put_object(
        fhir_json_key, json.dumps(bundle, ensure_ascii=False).encode("utf-8"), "application/json"
    )
    html_key = f"{job.project}/htmls/{file_identifier}.html"
    storage.put_object(html_key, html, "text/html")
    return html_key, hashlib.sha256(html).hexdigest(), fhir_json_key


def _load_document(
    job: JobPayload,
    original_identifier: str,
    params: list[tuple[str, str]],
    fhir_server: FhirServerInterface,
) -> dict:
    """The query of the job, narrowed to the one document by its identifier."""
    found = list(
        fhir_server.search(job.query.resource_type, params + [("identifier", original_identifier)])
    )
    if len(found) != 1:
        raise DomainError(
            code="FHIR_DOCUMENT_NOT_UNIQUE",
            message=f"Expected one document for '{original_identifier}', found {len(found)}.",
        )
    return found[0]
