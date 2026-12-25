# worker_fhir/domain/jobs.py
from __future__ import annotations

from contracts.jobs import JobPayload
from infrastructure.orchestrator import send_plan_failed
from utils.logging_utils import dev_logger, safe_logger

from domain.errors import DomainError
from domain.import_documents import import_documents


def run_job(job: JobPayload) -> None:
    safe_logger.info("job_picked_up | job_id=%s", job.job_id)
    try:
        import_documents(job)
    except DomainError as e:
        safe_logger.error("job_failed | job_id=%s", job.job_id, extra={"code": e.code})
        if dev_logger:
            dev_logger.exception(
                "job_failed_dev | job_id=%s", job.job_id, extra={"code": e.code, "meta": e.meta}
            )
        if e.code != "ORCHESTRATOR_UNAVAILABLE":
            send_plan_failed(job.job_id, str(e))
    except Exception:
        safe_logger.error("job_failed | job_id=%s", job.job_id, extra={"code": "INTERNAL_ERROR"})
        if dev_logger:
            dev_logger.exception("job_failed_dev | job_id=%s", job.job_id)
        send_plan_failed(job.job_id, "[INTERNAL_ERROR] Unexpected error in the worker.")
