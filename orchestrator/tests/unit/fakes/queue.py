# /orchestrator/tests/unit/fakes/queue.py
from domain.errors import ExternalServiceError
from infrastructure.interfaces.queue import (
    ConversionQueueInterface,
    FhirBundleImportQueueInterface,
    PrelabelQueueInterface,
)


class FakeConversionQueue(ConversionQueueInterface):
    def __init__(self):
        self.pushed = []

    def push_conversion_job(self, job_id, project, pdf_keys):
        self.pushed.append({"job_id": job_id, "project": project, "pdf_keys": pdf_keys})


class FakeFhirBundleImportQueue(FhirBundleImportQueueInterface):
    def __init__(self, fail=False):
        self.pushed = []
        self._fail = fail

    def push_fhir_bundle_import_job(
        self, job_id, project, date_from, date_to, max_sample_size, min_sample_size, query
    ):
        if self._fail:
            raise ExternalServiceError(
                code="REDIS_UNAVAILABLE", message="Could not push job to queue."
            )
        self.pushed.append(
            {
                "job_id": job_id,
                "project": project,
                "date_from": date_from,
                "date_to": date_to,
                "max_sample_size": max_sample_size,
                "min_sample_size": min_sample_size,
                "query": query,
            }
        )


class FakePrelabelQueue(PrelabelQueueInterface):
    def __init__(self):
        self.pushed = []

    def push_prelabel_job(self, payload):
        self.pushed.append(payload)
