# orchestrator/domain/fhir.py

from infrastructure.interfaces.queue import FhirBundleImportQueueInterface
from infrastructure.interfaces.repository import FhirImportRepositoryInterface
from infrastructure.interfaces.storage import StorageInterface

from domain.errors import AlreadyExists, ExternalServiceError, InvalidState, NotFound
from domain.models.fhir import (
    CancelFhirImportCommand,
    DiscardFhirImportCommand,
    FhirImportStatusCommand,
    FhirPlanCallbackCommand,
    StartFhirBundleImportCommand,
)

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


def handle_fhir_plan_callback(
    cmd: FhirPlanCallbackCommand, repo: FhirImportRepositoryInterface
) -> dict:
    """Takes the worker's plan (how many bundles exist and which of them are sampled).

    The orchestrator decides whether the import is feasible, the worker only reports. A
    plan that is not feasible fails the whole import, nothing is imported partially.
    """
    fhir_import = repo.get_fhir_import(cmd.job_id)
    if not fhir_import:
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")
    if fhir_import.status in ("cancelled", "failed"):
        return {"status": "ok", "continue": False}
    if fhir_import.status != "planning":
        raise InvalidState(
            code="FHIR_IMPORT_NOT_PLANNING",
            message=f"Import is already in state '{fhir_import.status}'.",
        )

    if not cmd.success:
        repo.fail_fhir_import(fhir_import.id, error=cmd.error or "planning failed")
        return {"status": "ok", "continue": False}

    found = cmd.candidates_found
    if found < fhir_import.min_sample_size:
        repo.fail_fhir_import(
            fhir_import.id,
            error=f"found {found} candidates, minimum {fhir_import.min_sample_size} required",
            candidates_found=found,
        )
        return {"status": "ok", "continue": False}

    expected = min(found, fhir_import.max_sample_size)
    sampled = found > expected
    plan_error = None
    if len(cmd.identifiers) != expected:
        plan_error = f"planned {len(cmd.identifiers)} bundles, expected {expected}"
    elif sampled and not cmd.sampling_seed:
        plan_error = "sampling seed is missing although candidates were sampled"
    if plan_error:
        repo.fail_fhir_import(fhir_import.id, error=plan_error, candidates_found=found)
        return {"status": "ok", "continue": False}

    for identifier in cmd.identifiers:
        repo.create_fhir_file(
            project=fhir_import.project,
            filename=f"{identifier}.html",
            fhir_identifier=identifier,
        )
    repo.set_fhir_import_plan(
        fhir_import.id,
        candidates_found=found,
        sampling_seed=cmd.sampling_seed if sampled else None,
        total_files=len(cmd.identifiers),
    )
    return {"status": "ok", "continue": True}


def cancel_fhir_import(cmd: CancelFhirImportCommand, repo: FhirImportRepositoryInterface) -> dict:
    fhir_import = repo.get_fhir_import(cmd.job_id)
    if not fhir_import:
        raise NotFound(code="FHIR_IMPORT_NOT_FOUND", message="FHIR import not found.")
    if fhir_import.status not in ("planning", "importing"):
        raise InvalidState(
            code="FHIR_IMPORT_NOT_CANCELLABLE",
            message=(
                f"Import is in state '{fhir_import.status}'; "
                "only an import that is 'planning' or 'importing' can be cancelled."
            ),
        )
    repo.cancel_fhir_import(fhir_import.id)
    return {"job_id": fhir_import.id, "status": "cancelled"}


def discard_fhir_import(
    cmd: DiscardFhirImportCommand,
    repo: FhirImportRepositoryInterface,
    storage: StorageInterface,
) -> dict:
    fhir_import = repo.get_fhir_import(cmd.job_id)
    if not fhir_import:
        return {"status": "already_gone"}
    if fhir_import.status not in ("failed", "cancelled"):
        raise InvalidState(
            code="FHIR_IMPORT_NOT_DISCARDABLE",
            message=(
                f"Import is in state '{fhir_import.status}'; "
                "only a 'failed' or 'cancelled' import can be discarded."
            ),
        )
    project = fhir_import.project
    repo.delete_project_cascade(project)
    repo.commit()
    storage.delete_prefix(project)
    return {"status": "discarded"}
