# orchestrator/tests/unit/fakes/fhir_import_repository.py
from db.models import FhirImport, Project
from infrastructure.interfaces.repository import FhirImportRepositoryInterface


class FakeFhirImportRepo(FhirImportRepositoryInterface):
    def __init__(self, existing_projects=None):
        self.projects = {
            name: Project(name=name, source="file_pdf") for name in (existing_projects or [])
        }
        self.fhir_imports = {}
        self.files = []
        self._next_id = 1
        self.commits = 0
        self.deleted_projects = []

    def project_exists(self, name):
        return name in self.projects

    def create_project(self, name, source):
        self.projects[name] = Project(name=name, source=source)

    def create_fhir_import(
        self,
        project,
        date_from,
        date_to,
        max_sample_size,
        min_sample_size,
        query_key,
        query_definition,
    ):
        job_id = self._next_id
        self._next_id += 1
        self.fhir_imports[job_id] = FhirImport(
            id=job_id,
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
        return job_id

    def get_fhir_import(self, job_id):
        return self.fhir_imports.get(job_id)

    def create_fhir_file(self, project, filename, fhir_identifier):
        self.files.append(
            {"project": project, "filename": filename, "fhir_identifier": fhir_identifier}
        )

    def set_fhir_import_plan(self, job_id, candidates_found, sampling_seed, total_files):
        row = self.fhir_imports[job_id]
        row.candidates_found = candidates_found
        row.sampling_seed = sampling_seed
        row.total_files = total_files
        row.status = "importing"

    def fail_fhir_import(self, job_id, error, candidates_found=None):
        row = self.fhir_imports[job_id]
        row.status = "failed"
        row.error = error
        if candidates_found is not None:
            row.candidates_found = candidates_found

    def cancel_fhir_import(self, job_id):
        self.fhir_imports[job_id].status = "cancelled"

    def delete_project_cascade(self, project):
        self.deleted_projects.append(project)
        self.projects.pop(project, None)
        self.fhir_imports = {
            job_id: row for job_id, row in self.fhir_imports.items() if row.project != project
        }
        self.files = [f for f in self.files if f["project"] != project]

    def commit(self):
        self.commits += 1
