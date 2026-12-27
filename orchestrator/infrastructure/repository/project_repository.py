# orchestrator/infrastructure/repository/project_repository.py

import os

from db.models import (
    ConversionJob,
    FhirImport,
    File,
    PrelabellingRun,
    Project,
    TaskGroundtruthAnnotation,
)
from infrastructure.interfaces.repository import ProjectRepositoryInterface
from sqlalchemy import or_
from utils.hashing import compute_document_set_hash, compute_labels_hash, compute_questions_hash


class ProjectRepository(ProjectRepositoryInterface):
    def __init__(self, db):
        self._db = db

    def project_exists(self, name: str) -> bool:
        return self._db.query(Project).filter(Project.name == name).first() is not None

    def get_project(self, name: str):
        return self._db.query(Project).filter(Project.name == name).first()

    def set_label_studio_id(self, name: str, label_studio_id: int) -> None:
        project = self._db.query(Project).filter(Project.name == name).first()
        if project:
            project.label_studio_id = label_studio_id
            self._db.flush()

    def get_label_studio_id(self, name: str) -> int | None:
        project = self._db.query(Project).filter(Project.name == name).first()
        return project.label_studio_id if project else None

    def get_projects_ready_for_upload(self) -> list:
        return (
            self._db.query(Project)
            .filter(
                Project.label_studio_id.isnot(None),
                Project.ls_tasks_uploaded.is_(False),
            )
            .all()
        )

    def get_projects_ready_for_prelabelling(self) -> list:
        # Keep the excluded states in sync with BLOCKING_RUN_STATES in domain/jobs.py
        return (
            self._db.query(Project)
            .outerjoin(PrelabellingRun, PrelabellingRun.project == Project.name)
            .filter(
                Project.ls_tasks_uploaded.is_(True),
                or_(
                    PrelabellingRun.id.is_(None),
                    PrelabellingRun.status.notin_(("pending", "running", "done")),
                ),
            )
            .all()
        )

    def is_import_or_conversion_done(self, name: str) -> bool:
        # The HTML files of a project come either from a PDF conversion or from a FHIR import.
        job = self._db.query(ConversionJob).filter(ConversionJob.project == name).first()
        if job and job.status == "done":
            return True
        fhir_import = self._db.query(FhirImport).filter(FhirImport.project == name).first()
        return bool(fhir_import and fhir_import.status == "done")

    def tasks_already_uploaded(self, name: str) -> bool:
        project = self._db.query(Project).filter(Project.name == name).first()
        return bool(project and project.ls_tasks_uploaded)

    def get_projects_ready_for_creation(self) -> list:
        return (
            self._db.query(Project)
            .outerjoin(ConversionJob, ConversionJob.project == Project.name)
            .outerjoin(FhirImport, FhirImport.project == Project.name)
            .filter(
                Project.label_studio_id.is_(None),
                or_(ConversionJob.status == "done", FhirImport.status == "done"),
            )
            .all()
        )

    def get_html_keys_for_project(self, name: str) -> list[str]:
        files = (
            self._db.query(File)
            .filter(
                File.project == name,
                File.html_key.isnot(None),
            )
            .all()
        )
        return [f.html_key for f in files]

    def set_ls_tasks_uploaded(self, name: str) -> None:
        project = self._db.query(Project).filter(Project.name == name).first()
        if project:
            project.ls_tasks_uploaded = True
            self._db.flush()

    def save_questions_and_labels(self, name: str, qal: dict) -> None:
        project = self._db.query(Project).filter(Project.name == name).first()
        if project:
            project.questions_and_labels = qal
            project.labels_hash = compute_labels_hash(qal.get("labels", []))
            project.questions_hash = compute_questions_hash(qal.get("questions", []))
            self._db.flush()

    def set_document_set_hash(self, name: str) -> None:
        # Called for every project once its ConversionJob is marked 'done'
        project = self._db.query(Project).filter(Project.name == name).first()
        if not project:
            return
        html_hashes = self.get_html_hashes_for_project(name)
        project.document_set_hash = compute_document_set_hash(html_hashes)
        self._db.flush()

    def list_projects_by_labels_and_documents(
        self, labels_hash: str, document_set_hash: str
    ) -> list:
        """Backs POST /project-links (comparison): every project with exactly this label
        set and this document set."""
        return (
            self._db.query(Project)
            .filter(
                Project.labels_hash == labels_hash,
                Project.document_set_hash == document_set_hash,
            )
            .order_by(Project.name.asc())
            .all()
        )

    def list_projects_by_labels_and_questions(self, labels_hash: str, questions_hash: str) -> list:
        """Backs POST /project-links (regression and drift): every project with exactly
        this label set and this question set, whatever its documents."""
        return (
            self._db.query(Project)
            .filter(
                Project.labels_hash == labels_hash,
                Project.questions_hash == questions_hash,
            )
            .order_by(Project.name.asc())
            .all()
        )

    def get_questions_and_labels(self, name: str) -> dict | None:
        project = self._db.query(Project).filter(Project.name == name).first()
        return project.questions_and_labels if project else None

    def is_groundtruth(self, name: str) -> bool:
        project = self._db.query(Project).filter(Project.name == name).first()
        return bool(project and project.groundtruth != "none")

    def get_groundtruth_scope(self, name: str) -> str:
        project = self._db.query(Project).filter(Project.name == name).first()
        return project.groundtruth if project else "none"

    def get_projects_ready_for_groundtruth(self) -> list[str]:
        rows = (
            self._db.query(Project.name)
            .filter(
                Project.document_set_hash.isnot(None),
                Project.groundtruth == "none",
            )
            .order_by(Project.name.asc())
            .all()
        )
        return [r[0] for r in rows]

    def set_groundtruth(self, name: str, scope: str) -> None:
        project = self._db.query(Project).filter(Project.name == name).first()
        if project:
            project.groundtruth = scope
            self._db.flush()

    def save_groundtruth_annotations(self, project: str, annotations: list[dict]) -> None:
        for row in annotations:
            self._db.add(
                TaskGroundtruthAnnotation(
                    project=project,
                    label_studio_task_id=row["task_id"],
                    filename=row["filename"],
                    annotations=row["labels"],
                )
            )
        self._db.flush()

    def list_groundtruth_projects(self) -> list:
        return self._db.query(Project).filter(Project.groundtruth != "none").all()

    def get_html_hashes_for_project(self, name: str) -> set[str]:
        files = self._db.query(File).filter(File.project == name).all()
        return {f.html_hash for f in files}

    def get_html_hash_by_html_filename(self, name: str) -> dict[str, str | None]:
        """Keyed by the name of the html file (the name of the Label Studio task), not by the
        name of the uploaded pdf."""
        files = self._db.query(File).filter(File.project == name, File.html_key.isnot(None)).all()
        return {os.path.basename(f.html_key): f.html_hash for f in files}

    def get_groundtruth_annotations(self, project: str) -> list:
        rows = (
            self._db.query(TaskGroundtruthAnnotation)
            .filter(TaskGroundtruthAnnotation.project == project)
            .all()
        )
        return [{"filename": r.filename, "labels": r.annotations or {}} for r in rows]
