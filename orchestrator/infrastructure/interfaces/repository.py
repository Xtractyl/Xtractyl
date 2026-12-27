# orchestrator/infrastructure/interfaces/repository.py
from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional


class ConversionRepositoryInterface(ABC):
    @abstractmethod
    def project_exists(self, name: str) -> bool: ...

    @abstractmethod
    def create_project(self, name: str, source: str) -> None: ...

    @abstractmethod
    def create_file(self, project: str, filename: str, pdf_key: str) -> None: ...

    @abstractmethod
    def create_conversion_job(self, project: str, total_files: int) -> int: ...

    @abstractmethod
    def get_conversion_job(self, job_id: int): ...

    @abstractmethod
    def get_pdf_keys_for_project(self, project: str) -> List[str]: ...

    @abstractmethod
    def delete_project_cascade(self, project: str) -> None: ...

    @abstractmethod
    def set_conversion_job_status(
        self, job_id: int, status: str, error: Optional[str] = None
    ) -> None: ...

    @abstractmethod
    def set_file_html_key(
        self,
        project: str,
        filename: str,
        html_key: str,
        pdf_hash: str | None = None,
        html_hash: str | None = None,
    ) -> None: ...

    @abstractmethod
    def set_file_error(self, project: str, filename: str, error: str) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def increment_converted_files(self, job_id: int) -> None: ...


class FhirImportRepositoryInterface(ABC):
    @abstractmethod
    def project_exists(self, name: str) -> bool: ...

    @abstractmethod
    def create_project(self, name: str, source: str) -> None: ...

    @abstractmethod
    def create_fhir_import(
        self,
        project: str,
        date_from: date,
        date_to: date,
        max_sample_size: int,
        min_sample_size: int,
        query_key: str,
        query_definition: dict,
    ) -> int: ...

    @abstractmethod
    def get_fhir_import(self, job_id: int): ...

    @abstractmethod
    def create_fhir_file(self, project: str, filename: str, fhir_identifier: str) -> None: ...

    @abstractmethod
    def set_fhir_import_plan(
        self,
        job_id: int,
        candidates_found: int,
        sampling_seed: str | None,
        total_files: int,
    ) -> None: ...

    @abstractmethod
    def get_fhir_file(self, project: str, fhir_identifier: str): ...

    @abstractmethod
    def set_fhir_file_result(
        self,
        project: str,
        fhir_identifier: str,
        html_key: str,
        html_hash: str,
        fhir_json_key: str,
    ) -> None: ...

    @abstractmethod
    def set_fhir_file_error(self, project: str, fhir_identifier: str, error: str) -> None: ...

    @abstractmethod
    def increment_imported_files(self, job_id: int) -> None: ...

    @abstractmethod
    def finish_fhir_import(self, job_id: int) -> None: ...

    @abstractmethod
    def fail_fhir_import(
        self, job_id: int, error: str, candidates_found: int | None = None
    ) -> None: ...

    @abstractmethod
    def cancel_fhir_import(self, job_id: int) -> None: ...

    @abstractmethod
    def delete_project_cascade(self, project: str) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...


class ProjectRepositoryInterface(ABC):
    @abstractmethod
    def project_exists(self, name: str) -> bool: ...

    @abstractmethod
    def get_project(self, name: str): ...

    @abstractmethod
    def set_label_studio_id(self, name: str, label_studio_id: int) -> None: ...

    @abstractmethod
    def get_label_studio_id(self, name: str) -> int | None: ...

    @abstractmethod
    def get_projects_ready_for_upload(self) -> list: ...

    @abstractmethod
    def get_projects_ready_for_prelabelling(self) -> list: ...

    @abstractmethod
    def get_projects_ready_for_creation(self) -> list: ...

    @abstractmethod
    def tasks_already_uploaded(self, name: str) -> bool: ...

    @abstractmethod
    def is_import_or_conversion_done(self, name: str) -> bool: ...

    @abstractmethod
    def get_html_keys_for_project(self, name: str) -> list[str]: ...

    @abstractmethod
    def set_ls_tasks_uploaded(self, name: str) -> None: ...

    @abstractmethod
    def save_questions_and_labels(self, name: str, qal: dict) -> None: ...

    @abstractmethod
    def get_questions_and_labels(self, name: str) -> dict | None: ...

    @abstractmethod
    def get_groundtruth_scope(self, name: str) -> str: ...

    @abstractmethod
    def get_projects_ready_for_groundtruth(self) -> list[str]: ...

    @abstractmethod
    def set_groundtruth(self, name: str, scope: str) -> None: ...

    @abstractmethod
    def list_groundtruth_projects(self) -> list: ...

    @abstractmethod
    def get_html_hashes_for_project(self, name: str) -> set[str]: ...

    @abstractmethod
    def get_html_hash_by_html_filename(self, name: str) -> dict[str, str | None]: ...

    @abstractmethod
    def get_groundtruth_annotations(self, project: str) -> list: ...

    @abstractmethod
    def is_groundtruth(self, name: str) -> bool: ...

    @abstractmethod
    def save_groundtruth_annotations(self, project: str, annotations: list[dict]) -> None: ...

    @abstractmethod
    def set_document_set_hash(self, name: str) -> None: ...

    @abstractmethod
    def list_projects_by_labels_and_documents(
        self, labels_hash: str, document_set_hash: str
    ) -> list: ...

    @abstractmethod
    def list_projects_by_labels_and_questions(
        self, labels_hash: str, questions_hash: str
    ) -> list: ...


class PrelabellingRunRepositoryInterface(ABC):
    @abstractmethod
    def create_run(
        self,
        project: str,
        model_id: int,
        system_prompt: str,
    ) -> int: ...

    @abstractmethod
    def get_run(self, job_id: int): ...

    @abstractmethod
    def fail_run(self, job_id: int, error: str | None) -> None: ...

    @abstractmethod
    def create_run_tasks(self, run_id: int, filenames: list[str]) -> None: ...

    @abstractmethod
    def get_pending_filenames(self, run_id: int) -> list[str]: ...

    @abstractmethod
    def save_run_task_result(
        self,
        prelabelling_run_id: int,
        filename: str,
        label_studio_task_id: int,
        status: str,
        error: str | None,
        result: dict,
    ) -> bool: ...

    @abstractmethod
    def derive_run_status(self, job_id: int) -> None: ...

    @abstractmethod
    def request_cancel(self, job_id: int) -> bool: ...

    @abstractmethod
    def apply_cancel(self, job_id: int) -> bool: ...

    @abstractmethod
    def get_run_status(self, job_id: int) -> str | None: ...

    @abstractmethod
    def count_run_tasks(self, run_id: int) -> tuple[int, int]: ...

    @abstractmethod
    def resume_run(self, job_id: int) -> bool: ...

    @abstractmethod
    def get_run_for_project(self, project: str): ...

    @abstractmethod
    def get_successful_run_tasks(self, prelabelling_run_id: int) -> list: ...

    @abstractmethod
    def list_done_runs(self) -> list: ...

    @abstractmethod
    def get_projects_ready_for_results(self) -> list[str]: ...


class EvaluationRepositoryInterface(ABC):
    @abstractmethod
    def save_evaluation(
        self,
        groundtruth_project: str,
        comparison_prelabelling_run_id: int,
        run_at: str,
        metrics_micro: dict,
        metrics_per_label: dict,
        filenames_count: int,
    ) -> int: ...

    @abstractmethod
    def find_evaluation(self, groundtruth_project: str, run_id: int): ...

    @abstractmethod
    def find_internal_evaluations_by_labels_and_document_set(
        self, labels_hash: str, document_set_hash: str
    ) -> list: ...

    @abstractmethod
    def find_internal_evaluations_by_configuration(
        self, labels_hash: str, questions_hash: str, model_digest: str, system_prompt_hash: str
    ) -> list: ...

    @abstractmethod
    def find_external_evaluations_by_labels_and_document_set(
        self, labels_hash: str, document_set_hash: str
    ) -> list: ...

    @abstractmethod
    def find_external_evaluations_by_configuration(
        self, labels_hash: str, questions_hash: str, model_digest: str, system_prompt_hash: str
    ) -> list: ...

    @abstractmethod
    def list_projects_with_evaluations(self) -> list[str]: ...

    @abstractmethod
    def list_projects_ready_for_comparison(self) -> list[str]: ...

    @abstractmethod
    def list_groundtruth_projects_for_comparison_run(
        self, comparison_prelabelling_run_id: int
    ) -> list[str]: ...


class ModelRepositoryInterface(ABC):
    @abstractmethod
    def get_by_digest(self, digest: str): ...

    @abstractmethod
    def get_by_id(self, model_id: int): ...

    @abstractmethod
    def get_by_archived_name(self, archived_name: str): ...

    @abstractmethod
    def list_archived_names(self) -> set[str]: ...

    @abstractmethod
    def touch(self, model_id: int) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...

    @abstractmethod
    def create(
        self,
        tag: str,
        digest: str,
        archived_name: str,
        size_bytes: int | None,
        family: str | None,
        parameter_size: str | None,
        quantization_level: str | None,
        ollama_version: str | None,
        pulled_via: str,
    ) -> int: ...
