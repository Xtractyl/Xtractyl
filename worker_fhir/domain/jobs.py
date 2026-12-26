# worker_fhir/domain/jobs.py
from __future__ import annotations

from contracts.jobs import JobPayload
from infrastructure.interfaces.fhir_server import FhirServerInterface
from infrastructure.interfaces.orchestrator import OrchestratorInterface
from infrastructure.interfaces.storage import StorageInterface
from utils.logging_utils import dev_logger, safe_logger

from domain.errors import DomainError
from domain.import_documents import import_documents


def run_job(
    job: JobPayload,
    orchestrator: OrchestratorInterface,
    fhir_server: FhirServerInterface,
    storage: StorageInterface,
) -> None:
    safe_logger.info("job_picked_up | job_id=%s", job.job_id)
    try:
        import_documents(job, orchestrator, fhir_server, storage)
    except DomainError as e:
        safe_logger.error("job_failed | job_id=%s", job.job_id, extra={"code": e.code})
        if dev_logger:
            dev_logger.exception(
                "job_failed_dev | job_id=%s", job.job_id, extra={"code": e.code, "meta": e.meta}
            )
        if e.code != "ORCHESTRATOR_UNAVAILABLE":
            orchestrator.send_plan_failed(job.job_id, str(e))
    except Exception:
        safe_logger.error("job_failed | job_id=%s", job.job_id, extra={"code": "INTERNAL_ERROR"})
        if dev_logger:
            dev_logger.exception("job_failed_dev | job_id=%s", job.job_id)
        orchestrator.send_plan_failed(
            job.job_id, "[INTERNAL_ERROR] Unexpected error in the worker."
        )
