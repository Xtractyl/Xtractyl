from __future__ import annotations

import os
import time

import requests
from contracts.orchestrator import (
    FileCallbackRequest,
    FileCallbackResponse,
    PlanCallbackRequest,
    PlanCallbackResponse,
)
from domain.errors import ExternalServiceError
from infrastructure.interfaces.orchestrator import OrchestratorInterface
from utils.logging_utils import dev_logger, safe_logger

ORCH_HOST = os.getenv("ORCH_CONTAINER_NAME", "orchestrator")
ORCH_PORT = os.getenv("ORCH_PORT", "5001")
ORCHESTRATOR_URL = f"http://{ORCH_HOST}:{ORCH_PORT}"

ORCH_TIMEOUT = 10
ORCH_PLAN_TIMEOUT = 60
ORCH_MAX_ATTEMPTS = int(os.getenv("ORCH_MAX_ATTEMPTS", "5"))
ORCH_RETRY_DELAY_SECONDS = float(os.getenv("ORCH_RETRY_DELAY_SECONDS", "10"))


class OrchestratorClient(OrchestratorInterface):
    def __init__(
        self,
        url: str = ORCHESTRATOR_URL,
        timeout: float = ORCH_TIMEOUT,
        plan_timeout: float = ORCH_PLAN_TIMEOUT,
        max_attempts: int = ORCH_MAX_ATTEMPTS,
        retry_delay: float = ORCH_RETRY_DELAY_SECONDS,
    ):
        self._url = url
        self._timeout = timeout
        self._plan_timeout = plan_timeout
        self._max_attempts = max_attempts
        self._retry_delay = retry_delay

    def send_plan_failed(self, job_id: int, error: str) -> None:
        request = PlanCallbackRequest(job_id=job_id, success=False, error=error)
        try:
            resp = self._post("/fhir/callback/plan", request.model_dump(mode="json"))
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

    def send_plan(
        self, job_id: int, candidates_found: int, sampling_seed: str | None, identifiers: list[str]
    ) -> bool:
        request = PlanCallbackRequest(
            job_id=job_id,
            success=True,
            candidates_found=candidates_found,
            sampling_seed=sampling_seed,
            identifiers=identifiers,
        )
        resp = self._post(
            "/fhir/callback/plan", request.model_dump(mode="json"), timeout=self._plan_timeout
        )
        return self._read_continue(resp, PlanCallbackResponse, "send_plan", job_id)

    def send_file(
        self, job_id: int, identifier: str, html_key: str, html_hash: str, fhir_json_key: str
    ) -> bool:
        request = FileCallbackRequest(
            job_id=job_id,
            identifier=identifier,
            success=True,
            html_key=html_key,
            html_hash=html_hash,
            fhir_json_key=fhir_json_key,
        )
        resp = self._post("/fhir/callback/file", request.model_dump(mode="json"))
        return self._read_continue(resp, FileCallbackResponse, "send_file", job_id)

    def send_file_failed(self, job_id: int, identifier: str, error: str) -> None:
        request = FileCallbackRequest(
            job_id=job_id, identifier=identifier, success=False, error=error
        )
        try:
            resp = self._post("/fhir/callback/file", request.model_dump(mode="json"))
        except ExternalServiceError as e:
            safe_logger.error("send_file_failed_failed | job_id=%s", job_id, extra={"code": e.code})
            if dev_logger:
                dev_logger.error(
                    "send_file_failed_failed_dev | job_id=%s | identifier=%s",
                    job_id,
                    identifier,
                    extra={"code": e.code, "meta": e.meta},
                )
            return
        if resp.status_code != 200:
            safe_logger.error(
                "send_file_failed_rejected | job_id=%s | status=%s",
                job_id,
                resp.status_code,
                extra={"code": "FILE_FAILED_REJECTED"},
            )
            if dev_logger:
                dev_logger.error(
                    "send_file_failed_rejected_dev | job_id=%s | identifier=%s | body=%s",
                    job_id,
                    identifier,
                    resp.text,
                    extra={"code": "FILE_FAILED_REJECTED"},
                )

    def _read_continue(
        self,
        resp: requests.Response,
        response_model: type[PlanCallbackResponse] | type[FileCallbackResponse],
        what: str,
        job_id: int,
    ) -> bool:
        """The answer of the orchestrator to a report: whether to go on. An import that is gone
        (404) or no longer waiting for the report (409) is nothing to go on with."""
        if resp.status_code in (404, 409):
            safe_logger.warning(
                "%s_not_accepted | job_id=%s | status=%s",
                what,
                job_id,
                resp.status_code,
                extra={"code": "REPORT_NOT_ACCEPTED"},
            )
            return False
        if resp.status_code != 200:
            raise ExternalServiceError(
                code="ORCHESTRATOR_REJECTED",
                message=f"Orchestrator rejected the report ({resp.status_code}).",
                meta={"status": resp.status_code, "body": resp.text[:500]},
            )
        try:
            return response_model.model_validate(resp.json()).continue_
        except ValueError as e:
            raise ExternalServiceError(
                code="ORCHESTRATOR_RESPONSE_INVALID",
                message="Orchestrator answered with an unexpected response.",
                meta={"body": resp.text[:500]},
            ) from e

    def _post(self, path: str, payload: dict, timeout: float | None = None) -> requests.Response:
        """POST to the orchestrator. Only a missing answer is retried, an answer (also an error
        one) is returned as it is."""
        delay = self._retry_delay
        last_error: requests.RequestException | None = None
        for attempt in range(1, self._max_attempts + 1):
            try:
                return requests.post(
                    f"{self._url}{path}", json=payload, timeout=timeout or self._timeout
                )
            except requests.RequestException as e:
                last_error = e
                if attempt < self._max_attempts:
                    time.sleep(delay)
                    delay *= 2
        raise ExternalServiceError(
            code="ORCHESTRATOR_UNAVAILABLE",
            message="Orchestrator is unavailable.",
            meta={"attempts": self._max_attempts, "error": str(last_error)},
        ) from last_error
