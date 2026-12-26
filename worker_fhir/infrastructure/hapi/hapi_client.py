# worker_fhir/infrastructure/hapi/hapi_client.py
from __future__ import annotations

import os
import time
from collections.abc import Iterator
from urllib.parse import urlsplit, urlunsplit

import requests
from domain.errors import ExternalServiceError
from infrastructure.interfaces.fhir_server import FhirServerInterface
from utils.logging_utils import dev_logger, safe_logger

FHIR_BASE_URL = os.getenv("FHIR_BASE_URL", "http://fhir:8080/fhir")
FHIR_TIMEOUT_SECONDS = float(os.getenv("FHIR_TIMEOUT_SECONDS", "30"))
FHIR_MAX_ATTEMPTS = int(os.getenv("FHIR_MAX_ATTEMPTS", "3"))
FHIR_RETRY_DELAY_SECONDS = float(os.getenv("FHIR_RETRY_DELAY_SECONDS", "2"))


class HapiClient(FhirServerInterface):
    def __init__(
        self,
        base_url: str = FHIR_BASE_URL,
        timeout: float = FHIR_TIMEOUT_SECONDS,
        max_attempts: int = FHIR_MAX_ATTEMPTS,
        retry_delay: float = FHIR_RETRY_DELAY_SECONDS,
    ):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_attempts = max_attempts
        self._retry_delay = retry_delay

    def search(self, resource_type: str, params: list[tuple[str, str]]) -> Iterator[dict]:
        page = self._get(f"{self._base_url}/{resource_type}", params)
        while True:
            for entry in page.get("entry") or []:
                # Resources that were only added to the result (_include) are not matches.
                if (entry.get("search") or {}).get("mode", "match") != "match":
                    continue
                resource = entry.get("resource")
                if isinstance(resource, dict):
                    yield resource
            next_url = _next_link(page)
            if not next_url:
                return
            page = self._get(self._rebase(next_url), None)

    def _rebase(self, url: str) -> str:
        """The server writes its own address into the links (e.g. http://localhost:8090), which
        is not where the worker reaches it. Path and query are kept, the address is ours."""
        link = urlsplit(url)
        base = urlsplit(self._base_url)
        return urlunsplit((base.scheme, base.netloc, link.path, link.query, ""))

    def _get(self, url: str, params: list[tuple[str, str]] | None) -> dict:
        delay = self._retry_delay
        last_error = "no answer"
        for attempt in range(1, self._max_attempts + 1):
            try:
                resp = requests.get(
                    url,
                    params=params,
                    headers={"Accept": "application/fhir+json"},
                    timeout=self._timeout,
                )
            except requests.RequestException as e:
                last_error = str(e)
            else:
                if resp.status_code < 400:
                    return _parse_search_result(resp)
                if resp.status_code < 500 and resp.status_code != 429:
                    raise ExternalServiceError(
                        code="FHIR_REQUEST_REJECTED",
                        message=f"The FHIR server rejected the request ({resp.status_code}).",
                        meta={"status": resp.status_code, "body": resp.text[:500]},
                    )
                last_error = f"status {resp.status_code}"
            if attempt < self._max_attempts:
                safe_logger.warning(
                    "fhir_request_retry | attempt=%s", attempt, extra={"code": "FHIR_RETRY"}
                )
                if dev_logger:
                    dev_logger.warning(
                        "fhir_request_retry_dev | attempt=%s | %s", attempt, last_error
                    )
                time.sleep(delay)
                delay *= 2
        raise ExternalServiceError(
            code="FHIR_SERVER_UNAVAILABLE",
            message="The FHIR server is unavailable.",
            meta={"attempts": self._max_attempts, "error": last_error},
        )


def _parse_search_result(resp: requests.Response) -> dict:
    try:
        body = resp.json()
    except ValueError:
        body = None
    if (
        not isinstance(body, dict)
        or body.get("resourceType") != "Bundle"
        or body.get("type") != "searchset"
    ):
        raise ExternalServiceError(
            code="FHIR_RESPONSE_INVALID",
            message="The FHIR server did not answer with a search result.",
        )
    return body


def _next_link(page: dict) -> str | None:
    for link in page.get("link") or []:
        if link.get("relation") == "next":
            return link.get("url")
    return None
