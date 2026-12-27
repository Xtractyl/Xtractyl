# orchestrator/infrastructure/repository/conversion_repository.py
from typing import List, Optional

from db.models import ConversionJob, FhirImport, File, Project
from domain.errors import NotFound
from infrastructure.interfaces.repository import ConversionRepositoryInterface
from sqlalchemy import func, update


class ConversionRepository(ConversionRepositoryInterface):
    def __init__(self, db):
        self._db = db

    def project_exists(self, name: str) -> bool:
        return self._db.query(Project).filter(Project.name == name).first() is not None

    def create_project(self, name: str, source: str) -> None:
        project = Project(name=name, source=source)
        self._db.add(project)
        self._db.flush()

    def create_file(self, project: str, filename: str, pdf_key: str) -> None:
        self._db.add(File(project=project, filename=filename, pdf_key=pdf_key))
        self._db.flush()

    def create_conversion_job(self, project: str, total_files: int) -> int:
        job = ConversionJob(
            project=project,
            status="pending",
            total_files=total_files,
            converted_files=0,
        )
        self._db.add(job)
        self._db.flush()
        self._db.refresh(job)
        return job.id

    def get_conversion_job(self, job_id: int):
        return self._db.query(ConversionJob).filter(ConversionJob.id == job_id).first()

    def get_pdf_keys_for_project(self, project: str) -> List[str]:
        files = self._db.query(File).filter(File.project == project).all()
        return [f.pdf_key for f in files if f.pdf_key]

    def delete_project_cascade(self, project: str) -> None:
        self._db.query(File).filter(File.project == project).delete()
        self._db.query(ConversionJob).filter(ConversionJob.project == project).delete()
        self._db.query(FhirImport).filter(FhirImport.project == project).delete()
        self._db.query(Project).filter(Project.name == project).delete()

    def set_conversion_job_status(
        self, job_id: int, status: str, error: Optional[str] = None
    ) -> None:
        job = self.get_conversion_job(job_id)
        if not job:
            raise NotFound(
                code="CONVERSION_JOB_VANISHED",
                message=f"Conversion job {job_id} no longer exists.",
            )
        job.status = status
        if error:
            job.error = error
        self._db.flush()

    def set_file_html_key(
        self,
        project: str,
        filename: str,
        html_key: str,
        pdf_hash: str | None = None,
        html_hash: str | None = None,
    ) -> None:
        file_record = (
            self._db.query(File).filter(File.project == project, File.filename == filename).first()
        )
        if not file_record:
            raise NotFound(
                code="FILE_NOT_FOUND",
                message=f"File '{filename}' not found for project '{project}'.",
            )
        file_record.html_key = html_key
        if pdf_hash:
            file_record.pdf_hash = pdf_hash
        if html_hash:
            file_record.html_hash = html_hash
        self._db.flush()

    def set_file_error(self, project: str, filename: str, error: str) -> None:
        file_record = (
            self._db.query(File).filter(File.project == project, File.filename == filename).first()
        )
        if file_record:
            file_record.error = error
            self._db.flush()

    def commit(self) -> None:
        self._db.commit()

    def increment_converted_files(self, job_id: int) -> None:
        self._db.execute(
            update(ConversionJob)
            .where(ConversionJob.id == job_id)
            .values(
                converted_files=ConversionJob.converted_files + 1,
                updated_at=func.now(),
            )
        )
        self._db.flush()
