# orchestrator/infrastructure/repository/fhir_import_repository.py
from datetime import date

from db.models import FhirImport, File, Project
from infrastructure.interfaces.repository import FhirImportRepositoryInterface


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
    ) -> int:
        fhir_import = FhirImport(
            project=project,
            date_from=date_from,
            date_to=date_to,
            max_sample_size=max_sample_size,
            min_sample_size=min_sample_size,
            status="planning",
            imported_files=0,
        )
        self._db.add(fhir_import)
        self._db.flush()
        self._db.refresh(fhir_import)
        return fhir_import.id

    def get_fhir_import(self, job_id: int):
        return self._db.query(FhirImport).filter(FhirImport.id == job_id).first()

    def delete_project_cascade(self, project: str) -> None:
        self._db.query(FhirImport).filter(FhirImport.project == project).delete()
        self._db.query(File).filter(File.project == project).delete()
        self._db.query(Project).filter(Project.name == project).delete()

    def commit(self) -> None:
        self._db.commit()
