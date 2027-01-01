# worker_fhir/infrastructure/hapi/hapi_client.py
from __future__ import annotations

import os
from collections.abc import Iterator

import requests
from domain.errors import ExternalServiceError
from infrastructure.interfaces.fhir_server import FhirServerInterface

FHIR_BASE_URL = os.getenv("FHIR_BASE_URL", "http://fhir:8080/fhir")
FHIR_TIMEOUT_SECONDS = float(os.getenv("FHIR_TIMEOUT_SECONDS", "30"))


class HapiClient(FhirServerInterface):
    def __init__(
        self,
        base_url: str = FHIR_BASE_URL,
        timeout: float = FHIR_TIMEOUT_SECONDS,
    ):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def search(self, resource_type: str, params: list[tuple[str, str]]) -> Iterator[dict]:
        """Every resource that matches the search, page by page."""
        url = f"{self._base_url}/{resource_type}"
        while url:
            try:
                resp = requests.get(
                    url,
                    params=params,
                    headers={"Accept": "application/fhir+json"},
                    timeout=self._timeout,
                )
                resp.raise_for_status()
                page = resp.json()
            except requests.RequestException as e:
                raise ExternalServiceError(
                    code="FHIR_REQUEST_FAILED",
                    message="The request to the FHIR server failed.",
                    meta={"error": str(e)},
                )

            for entry in page.get("entry", []):
                yield entry["resource"]

            url = None
            params = None  # the link to the next page already contains them
            for link in page.get("link", []):
                if link["relation"] == "next":
                    url = link["url"]
