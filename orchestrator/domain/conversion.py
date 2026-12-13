# orchestrator/domain/conversion.py


from infrastructure.interfaces.queue import ConversionQueueInterface
from infrastructure.interfaces.repository import (
    ConversionRepositoryInterface,
    ProjectRepositoryInterface,
)
from infrastructure.interfaces.storage import StorageInterface

from domain.errors import AlreadyExists, InvalidState, NotFound
from domain.models.conversion import (
    CancelConversionCommand,
    ConversionCallbackCommand,
    ConversionStatusCommand,
    ConvertCommand,
    DiscardConversionCommand,
    PrepareConversionCommand,
)


def prepare_conversion(
    cmd: PrepareConversionCommand, storage: StorageInterface, repo: ConversionRepositoryInterface
) -> dict:
    if repo.project_exists(cmd.project):
        raise AlreadyExists(
            code="PROJECT_ALREADY_EXISTS",
            message="A project with this name already exists.",
        )
    repo.create_project(cmd.project, source="file_pdf")
    storage.ensure_bucket()
    presigned_urls = []
    for filename in cmd.filenames:
        pdf_key = f"{cmd.project}/pdfs/{filename}"
        repo.create_file(project=cmd.project, filename=filename, pdf_key=pdf_key)
        url = storage.presigned_put(pdf_key)
        presigned_urls.append({"filename": filename, "upload_url": url, "pdf_key": pdf_key})
    job_id = repo.create_conversion_job(project=cmd.project, total_files=len(cmd.filenames))
    return {"job_id": job_id, "presigned_urls": presigned_urls}


def start_conversion(
    cmd: ConvertCommand, repo: ConversionRepositoryInterface, queue: ConversionQueueInterface
) -> dict:
    job = repo.get_conversion_job(cmd.job_id)
    if not job:
        raise NotFound(code="CONVERSION_JOB_NOT_FOUND", message="Conversion job not found.")
    if job.status != "pending":
        raise InvalidState(
            code="JOB_NOT_PENDING", message=f"Job is already in state '{job.status}'."
        )
    pdf_keys = repo.get_pdf_keys_for_project(job.project)
    repo.set_conversion_job_status(job.id, "converting")
    queue.push_conversion_job(
        job_id=job.id,
        project=job.project,
        pdf_keys=pdf_keys,
    )
    return {"job_id": job.id, "status": "converting"}


def discard_conversion(
    cmd: DiscardConversionCommand,
    repo: ConversionRepositoryInterface,
    storage: StorageInterface,
) -> dict:
    job = repo.get_conversion_job(cmd.job_id)
    if not job:
        return {"status": "already_gone"}
    if job.status not in ("pending", "failed", "cancelled"):
        raise InvalidState(
            code="JOB_NOT_DISCARDABLE",
            message="Job has already started converting; cannot discard.",
        )
    repo.delete_project_cascade(job.project)
    repo.commit()  # make DB state persistent before making irreversible storage change
    storage.delete_prefix(job.project)
    return {"status": "discarded"}


def cancel_conversion(
    cmd: CancelConversionCommand,
    repo: ConversionRepositoryInterface,
) -> dict:
    job = repo.get_conversion_job(cmd.job_id)
    if not job:
        raise NotFound(code="CONVERSION_JOB_NOT_FOUND", message="Conversion job not found.")
    if job.status != "converting":
        raise InvalidState(
            code="JOB_NOT_CANCELLABLE",
            message=f"Job is in state '{job.status}'; only a job that is 'converting' can be cancelled.",
        )
    repo.set_conversion_job_status(job.id, "cancelled")
    return {"job_id": job.id, "status": "cancelled"}


def get_conversion_status(
    cmd: ConversionStatusCommand, repo: ConversionRepositoryInterface
) -> dict:
    job = repo.get_conversion_job(cmd.job_id)
    if not job:
        raise NotFound(code="CONVERSION_JOB_NOT_FOUND", message="Conversion job not found.")
    return {
        "job_id": job.id,
        "status": job.status,
        "total_files": job.total_files,
        "converted_files": job.converted_files,
        "error": job.error,
    }


def handle_conversion_callback(
    cmd: ConversionCallbackCommand,
    repo: ConversionRepositoryInterface,
    project_repo: ProjectRepositoryInterface,
) -> dict:
    job = repo.get_conversion_job(cmd.job_id)
    if not job:
        raise NotFound(code="CONVERSION_JOB_NOT_FOUND", message="Conversion job not found.")
    if job.status == "cancelled":
        # avoids writing to a file/job
        # row that's about to be deleted
        return {"status": "ok", "continue": False}
    error = None if cmd.success else (cmd.error or "conversion failed")
    if cmd.success and cmd.html_hash in project_repo.get_html_hashes_for_project(job.project):
        # Evaluation matches ground truth and predictions by html_hash, so within one project
        # a document must not occur twice (under two filenames).
        error = "identical document content as another file in this project"
    if error:
        repo.set_file_error(
            project=job.project,
            filename=cmd.filename,
            error=error,
        )
        repo.increment_converted_files(job.id)
        if job.status != "failed":
            repo.set_conversion_job_status(
                job.id,
                "failed",
                error=f"{cmd.filename}: {error}",
            )
        return {"status": "ok", "continue": False}

    repo.set_file_html_key(
        project=job.project,
        filename=cmd.filename,
        html_key=cmd.html_key,
        pdf_hash=cmd.pdf_hash,
        html_hash=cmd.html_hash,
    )
    repo.increment_converted_files(job.id)
    updated_job = repo.get_conversion_job(cmd.job_id)
    if updated_job.status in ("failed", "cancelled"):
        # "failed" is unreachable here under the current strictly sequential
        # single-worker processing (fail-fast breaks the per-file loop immediately,
        # see above vor the eraly return) — kept as a guard for a future intra-job parallelization where this race
        # could actually occur. "cancelled" IS reachable today: cancel arrives via a
        # separate endpoint call while a file conversion is already in flight, so the
        # callback for that in-flight file can land after the status already flipped.
        return {"status": "ok", "continue": False}

    if updated_job.converted_files >= updated_job.total_files:
        repo.set_conversion_job_status(job.id, "done")
        # Set for every project, not just groundtruth ones, the moment its
        # document set becomes final — closes the gap where a purely-manual
        # first GT set (annotated without ever running prelabelling first)
        # previously had no document_set_hash to be matched against at all.
        # See domain/evaluation.py's sync_missing_evaluations for the read
        # side of this.
        project_repo.set_document_set_hash(job.project)
        return {"status": "ok", "continue": False}

    return {"status": "ok", "continue": True}
