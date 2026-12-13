# orchestrator/domain/fhir.py

from infrastructure.interfaces.queue import FhirBundleImportQueueInterface
from infrastructure.interfaces.repository import FhirImportRepositoryInterface

from domain.errors import AlreadyExists, ExternalServiceError, NotFound
from domain.models.fhir import FhirImportStatusCommand, StartFhirBundleImportCommand

SOURCE_FHIR_HTML = "fhir_html"


def start_fhir_bundle_import(
    cmd: StartFhirBundleImportCommand,
    repo: FhirImportRepositoryInterface,
    queue: FhirBundleImportQueueInterface,
) -> dict:
    if repo.project_exists(cmd.project):
        raise AlreadyExists(
            code="PROJECT_ALREADY_EXISTS",
            message="A project with this name already exists.",
        )
    repo.create_project(cmd.project, source=SOURCE_FHIR_HTML)
    job_id = repo.create_fhir_import(
        project=cmd.project,
        date_from=cmd.date_from,
        date_to=cmd.date_to,
        max_sample_size=cmd.max_sample_size,
        min_sample_size=cmd.min_sample_size,
    )
    # Commit before queueing, the worker's first callback must already find the row.
    repo.commit()
    try:
        queue.push_fhir_bundle_import_job(
            job_id=job_id,
            project=cmd.project,
            date_from=cmd.date_from.isoformat(),
            date_to=cmd.date_to.isoformat(),
            max_sample_size=cmd.max_sample_size,
            min_sample_size=cmd.min_sample_size,
        )
    except ExternalServiceError:
        repo.delete_project_cascade(cmd.project)
        repo.commit()
        raise
    return {"job_id": job_id, "status": "planning"}


def get_fhir_import_status(
    cmd: FhirImportStatusCommand, repo: FhirImportRepositoryInterface
) -> dict:
    fhir_import = repo.get_fhir_import(cmd.job_id)
    if not fhir_import:
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")
    return {
        "job_id": fhir_import.id,
        "status": fhir_import.status,
        "total_files": fhir_import.total_files,
        "imported_files": fhir_import.imported_files,
        "candidates_found": fhir_import.candidates_found,
        "error": fhir_import.error,
    }
