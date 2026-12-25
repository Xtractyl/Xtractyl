# worker_fhir/infrastructure/orchestrator.py
from __future__ import annotations

import os
import time

import requests
from contracts.orchestrator import PlanCallbackRequest
from domain.errors import ExternalServiceError
from utils.logging_utils import dev_logger, safe_logger

ORCH_HOST = os.getenv("ORCH_CONTAINER_NAME", "orchestrator")
ORCH_PORT = os.getenv("ORCH_PORT", "5001")
ORCHESTRATOR_URL = f"http://{ORCH_HOST}:{ORCH_PORT}"

ORCH_TIMEOUT = 10
ORCH_MAX_ATTEMPTS = int(os.getenv("ORCH_MAX_ATTEMPTS", "5"))
ORCH_RETRY_DELAY_SECONDS = float(os.getenv("ORCH_RETRY_DELAY_SECONDS", "10"))


def _post(path: str, payload: dict) -> requests.Response:
    """POST to the orchestrator. Only a missing answer is retried, an answer (also an error one)
    is returned as it is."""
    delay = ORCH_RETRY_DELAY_SECONDS
    last_error: requests.RequestException | None = None
    for attempt in range(1, ORCH_MAX_ATTEMPTS + 1):
        try:
            return requests.post(f"{ORCHESTRATOR_URL}{path}", json=payload, timeout=ORCH_TIMEOUT)
        except requests.RequestException as e:
            last_error = e
            if attempt < ORCH_MAX_ATTEMPTS:
                time.sleep(delay)
                delay *= 2
    raise ExternalServiceError(
        code="ORCHESTRATOR_UNAVAILABLE",
        message="Orchestrator is unavailable.",
        meta={"attempts": ORCH_MAX_ATTEMPTS, "error": str(last_error)},
    ) from last_error


def send_plan_failed(job_id: int, error: str) -> None:
    """Reports that no plan could be made. Never raises: the import is failing anyway, so a
    lost report is only logged (the import then stays on 'planning' until it is cancelled)."""
    request = PlanCallbackRequest(job_id=job_id, success=False, error=error)
    try:
        resp = _post("/fhir/callback/plan", request.model_dump(mode="json"))
    except ExternalServiceError as e:
        safe_logger.error("send_plan_failed_failed | job_id=%s", job_id, extra={"code": e.code})
        if dev_logger:
            dev_logger.error(
                "send_plan_failed_failed_dev | job_id=%s",
                job_id,
                extra={"code": e.code, "meta": e.meta},
            )
        return
    if resp.status_code != 200:
        safe_logger.error(
            "send_plan_failed_rejected | job_id=%s | status=%s",
            job_id,
            resp.status_code,
            extra={"code": "PLAN_FAILED_REJECTED"},
        )
        if dev_logger:
            dev_logger.error(
                "send_plan_failed_rejected_dev | job_id=%s | body=%s",
                job_id,
                resp.text,
                extra={"code": "PLAN_FAILED_REJECTED"},
            )
