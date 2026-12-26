# orchestrator/infrastructure/repository/fhir_import_repository.py
from datetime import date

from db.models import FhirImport, File, Project
from infrastructure.interfaces.repository import FhirImportRepositoryInterface
from sqlalchemy import func, update


class FhirImportRepository(FhirImportRepositoryInterface):
    def __init__(self, db):
        self._db = db

    def project_exists(self, name: str) -> bool:
        return self._db.query(Project).filter(Project.name == name).first() is not None

    def create_project(self, name: str, source: str) -> None:
        self._db.add(Project(name=name, source=source))
        self._db.flush()

    def create_fhir_import(
        self,
        project: str,
        date_from: date,
        date_to: date,
        max_sample_size: int,
        min_sample_size: int,
        query_key: str,
        query_definition: dict,
    ) -> int:
        fhir_import = FhirImport(
            project=project,
            date_from=date_from,
            date_to=date_to,
            max_sample_size=max_sample_size,
            min_sample_size=min_sample_size,
            query_key=query_key,
            query_definition=query_definition,
            status="planning",
            imported_files=0,
        )
        self._db.add(fhir_import)
        self._db.flush()
        self._db.refresh(fhir_import)
        return fhir_import.id

    def get_fhir_import(self, job_id: int):
        return self._db.query(FhirImport).filter(FhirImport.id == job_id).first()

    def create_fhir_file(self, project: str, filename: str, fhir_identifier: str) -> None:
        self._db.add(File(project=project, filename=filename, fhir_identifier=fhir_identifier))

    def get_fhir_file(self, project: str, fhir_identifier: str):
        return (
            self._db.query(File)
            .filter(File.project == project, File.fhir_identifier == fhir_identifier)
            .first()
        )

    def set_fhir_file_result(
        self,
        project: str,
        fhir_identifier: str,
        html_key: str,
        html_hash: str,
        fhir_json_key: str,
    ) -> None:
        file_record = self.get_fhir_file(project, fhir_identifier)
        file_record.html_key = html_key
        file_record.html_hash = html_hash
        file_record.fhir_json_key = fhir_json_key
        self._db.flush()

    def set_fhir_file_error(self, project: str, fhir_identifier: str, error: str) -> None:
        file_record = self.get_fhir_file(project, fhir_identifier)
        file_record.error = error
        self._db.flush()

    def increment_imported_files(self, job_id: int) -> None:
        self._db.execute(
            update(FhirImport)
            .where(FhirImport.id == job_id)
            .values(imported_files=FhirImport.imported_files + 1, updated_at=func.now())
        )
        self._db.flush()

    def finish_fhir_import(self, job_id: int) -> None:
        fhir_import = self.get_fhir_import(job_id)
        fhir_import.status = "done"
        self._db.flush()

    def set_fhir_import_plan(
        self,
        job_id: int,
        candidates_found: int,
        sampling_seed: str | None,
        total_files: int,
    ) -> None:
        fhir_import = self.get_fhir_import(job_id)
        fhir_import.candidates_found = candidates_found
        fhir_import.sampling_seed = sampling_seed
        fhir_import.total_files = total_files
        fhir_import.status = "importing"
        self._db.flush()

    def fail_fhir_import(
        self, job_id: int, error: str, candidates_found: int | None = None
    ) -> None:
        fhir_import = self.get_fhir_import(job_id)
        fhir_import.status = "failed"
        fhir_import.error = error
        if candidates_found is not None:
            fhir_import.candidates_found = candidates_found
        self._db.flush()

    def cancel_fhir_import(self, job_id: int) -> None:
        fhir_import = self.get_fhir_import(job_id)
        fhir_import.status = "cancelled"
        self._db.flush()

    def delete_project_cascade(self, project: str) -> None:
        self._db.query(FhirImport).filter(FhirImport.project == project).delete()
        self._db.query(File).filter(File.project == project).delete()
        self._db.query(Project).filter(Project.name == project).delete()

    def commit(self) -> None:
        self._db.commit()
