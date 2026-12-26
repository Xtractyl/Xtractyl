# worker_fhir/app.py
from __future__ import annotations

import json
import os
import time

import redis
from contracts.jobs import JobPayload
from domain.jobs import run_job
from infrastructure.hapi.hapi_client import HapiClient
from infrastructure.interfaces.orchestrator import OrchestratorInterface
from infrastructure.minio.minio_storage import MinioStorage
from infrastructure.orchestrator.orchestrator_client import OrchestratorClient
from pydantic import ValidationError
from utils.logging_utils import dev_logger, safe_logger

r = redis.Redis(
    host=os.getenv("REDIS_HOST", "job_queue"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=2,
    decode_responses=True,
)

QUEUE = "fhir_import_jobs"

REDIS_RETRY_DELAY_SECONDS = float(os.getenv("REDIS_RETRY_DELAY_SECONDS", "5"))
REDIS_RETRY_MAX_DELAY_SECONDS = float(os.getenv("REDIS_RETRY_MAX_DELAY_SECONDS", "60"))


def _extract_job_id(raw: str) -> int | None:
    """The job id of a payload that is otherwise unusable, if it has one."""
    try:
        job_id = json.loads(raw).get("job_id")
    except (ValueError, AttributeError):
        return None
    if isinstance(job_id, int) and not isinstance(job_id, bool):
        return job_id
    return None


def _handle_invalid_payload(
    raw: str, error: Exception, orchestrator: OrchestratorInterface
) -> None:
    safe_logger.error("invalid_payload", extra={"code": "INVALID_PAYLOAD"})
    if dev_logger:
        dev_logger.error(
            "invalid_payload_dev | error=%s | payload=%s",
            error,
            raw,
            extra={"code": "INVALID_PAYLOAD"},
        )
    job_id = _extract_job_id(raw)
    if job_id is not None:
        orchestrator.send_plan_failed(job_id, "[INVALID_PAYLOAD] The job payload is invalid.")


def main() -> None:
    safe_logger.info("worker_starting")
    orchestrator = OrchestratorClient()
    fhir_server = HapiClient()
    storage = MinioStorage()
    redis_down = False
    delay = REDIS_RETRY_DELAY_SECONDS
    while True:
        try:
            item = r.blpop(QUEUE, timeout=5)
        except redis.RedisError as e:
            if not redis_down:  # one log entry per outage, not one per attempt
                redis_down = True
                safe_logger.error("redis_unavailable", extra={"code": "REDIS_UNAVAILABLE"})
                if dev_logger:
                    dev_logger.error(
                        "redis_unavailable_dev | error=%s", e, extra={"code": "REDIS_UNAVAILABLE"}
                    )
            time.sleep(delay)
            delay = min(delay * 2, REDIS_RETRY_MAX_DELAY_SECONDS)
            continue
        if redis_down:
            safe_logger.info("redis_recovered")
            redis_down = False
            delay = REDIS_RETRY_DELAY_SECONDS
        if not item:
            continue
        _, raw = item
        try:
            job = JobPayload.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as e:
            _handle_invalid_payload(raw, e, orchestrator)
            continue
        run_job(job, orchestrator, fhir_server, storage)


if __name__ == "__main__":
    main()
