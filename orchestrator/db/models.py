# orchestrator/db/models.py

from sqlalchemy import (
    TIMESTAMP,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False, unique=True)
    source = Column(Text, nullable=False)
    label_studio_id = Column(Integer, nullable=True)
    groundtruth = Column(
        Text,
        nullable=False,
        default="none",
    )
    ls_tasks_uploaded = Column(Boolean, nullable=False, default=False)
    questions_and_labels = Column(JSONB, nullable=True)
    labels_hash = Column(Text, nullable=True)
    questions_hash = Column(Text, nullable=True)
    document_set_hash = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "source IN ('file_pdf', 'fhir_pdf', 'fhir_html')",
            name="ck_projects_source_values",
        ),
        CheckConstraint(
            "groundtruth IN ('none', 'internal', 'external')",
            name="ck_projects_groundtruth_values",
        ),
        # Prevents two groundtruth sets that are, in substance, exact
        # duplicates (same label set, same documents) from both being
        # registered as active groundtruth at the same time. Deliberately
        # excludes questions_hash: the ground truth itself (label values
        # tied to documents) doesn't depend on how the extraction questions
        # happen to be phrased, so two GT sets differing only in question
        # wording over the same documents/labels are still duplicates.
        Index(
            "uq_external_groundtruth_labels_documents",
            "labels_hash",
            "document_set_hash",
            unique=True,
            postgresql_where=text("groundtruth = 'external'"),
        ),
        # No equivalent uniqueness constraint for internal groundtruth sets:
        # an internal GT is only ever matched against its own originating
        # project's own run (see sync_missing_evaluations), never against
        # other projects, so multiple internal GTs coincidentally sharing
        # the same labels/documents combination create no ambiguity.
    )


class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True)
    project = Column(Text, ForeignKey("projects.name"), nullable=False)
    filename = Column(Text, nullable=False)
    pdf_key = Column(Text, nullable=True)
    html_key = Column(Text, nullable=True)
    pdf_hash = Column(Text, nullable=True)
    html_hash = Column(Text, nullable=True)
    fhir_identifier = Column(Text, nullable=True)
    fhir_json_key = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("project", "filename", name="uq_files_project_filename"),
        UniqueConstraint("project", "fhir_identifier", name="uq_files_project_fhir_identifier"),
    )


class FhirImport(Base):
    __tablename__ = "fhir_imports"

    id = Column(Integer, primary_key=True)
    project = Column(Text, ForeignKey("projects.name"), nullable=False)
    date_from = Column(Date, nullable=False)
    date_to = Column(Date, nullable=False)
    max_sample_size = Column(Integer, nullable=False)
    min_sample_size = Column(Integer, nullable=False)
    query_key = Column(Text, nullable=False)
    query_definition = Column(JSONB, nullable=False)
    candidates_found = Column(Integer, nullable=True)
    sampling_seed = Column(Text, nullable=True)
    status = Column(Text, nullable=False, default="planning")
    total_files = Column(Integer, nullable=True)
    imported_files = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("project", name="uq_fhir_imports_project"),
        CheckConstraint(
            "status IN ('planning', 'importing', 'done', 'failed', 'cancelled')",
            name="ck_fhir_imports_status_values",
        ),
        CheckConstraint("date_from <= date_to", name="ck_fhir_imports_date_range"),
        CheckConstraint("max_sample_size >= 1", name="ck_fhir_imports_max_sample_size_positive"),
        CheckConstraint("min_sample_size >= 1", name="ck_fhir_imports_min_sample_size_positive"),
        CheckConstraint(
            "min_sample_size <= max_sample_size", name="ck_fhir_imports_min_not_above_max"
        ),
    )


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True)
    groundtruth_project = Column(Text, ForeignKey("projects.name"), nullable=False)
    comparison_prelabelling_run_id = Column(
        Integer, ForeignKey("prelabelling_runs.id"), nullable=False
    )
    run_at = Column(TIMESTAMP(timezone=True), nullable=False)
    metrics_micro = Column(JSONB, nullable=True)
    metrics_per_label = Column(JSONB, nullable=True)
    filenames_count = Column(Integer, nullable=True)
    task_metrics = Column(JSONB, nullable=True)
    performance = Column(JSONB, nullable=True)
    labels = Column(JSONB, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            # A given run should never be evaluated twice against the same
            # groundtruth set — protects against the two automatic triggers
            # (run-finished, gt-created) racing each other and both firing.
            # runnin against different groundtruth sets will only be allowed for
            # 1 internal groundtruth and 1 external groundtruth
            "groundtruth_project",
            "comparison_prelabelling_run_id",
            name="uq_evaluations_gt_project_run",
        ),
    )


class ConversionJob(Base):
    __tablename__ = "conversion_jobs"

    id = Column(Integer, primary_key=True)
    project = Column(Text, ForeignKey("projects.name"), nullable=False)
    status = Column(Text, nullable=False, default="pending")
    total_files = Column(Integer, nullable=False)
    converted_files = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'converting', 'done', 'failed', 'cancelled')",
            name="ck_conversion_jobs_status_values",
        ),
    )


class Model(Base):
    __tablename__ = "models"

    id = Column(Integer, primary_key=True)
    tag = Column(Text, nullable=False)
    digest = Column(Text, nullable=False)
    archived_name = Column(Text, nullable=False, unique=True)
    size_bytes = Column(BigInteger, nullable=True)
    family = Column(Text, nullable=True)
    parameter_size = Column(Text, nullable=True)
    quantization_level = Column(Text, nullable=True)
    ollama_version = Column(Text, nullable=True)
    pulled_via = Column(Text, nullable=True)
    status = Column(Text, nullable=False, default="downloaded")
    first_seen_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    last_confirmed_at = Column(
        TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (UniqueConstraint("digest", name="uq_models_digest"),)


class PrelabellingRun(Base):
    __tablename__ = "prelabelling_runs"

    id = Column(Integer, primary_key=True)
    project = Column(Text, ForeignKey("projects.name"), nullable=False)
    system_prompt_hash = Column(Text, nullable=True)
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False)
    system_prompt = Column(Text, nullable=True)
    status = Column(Text, nullable=False, default="pending")
    error = Column(Text, nullable=True)
    cancel_requested = Column(Boolean, nullable=False, default=False, server_default="false")
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("project", name="uq_prelabelling_runs_project"),
        CheckConstraint(
            "status IN ('pending', 'running', 'done', 'failed', 'cancelled', 'incomplete')",
            name="ck_prelabelling_runs_status_values",
        ),
    )


class PrelabellingRunTask(Base):
    __tablename__ = "prelabelling_run_tasks"

    id = Column(Integer, primary_key=True)
    prelabelling_run_id = Column(Integer, ForeignKey("prelabelling_runs.id"), nullable=False)
    filename = Column(Text, nullable=False)
    label_studio_task_id = Column(Integer, nullable=True)
    status = Column(Text, nullable=False, default="pending", server_default="pending")
    error = Column(Text, nullable=True)
    predictions = Column(JSONB, nullable=True)
    raw_llm_answers = Column(JSONB, nullable=True)
    dom_match_diagnostics = Column(JSONB, nullable=True)
    dom_match_by_label = Column(JSONB, nullable=True)
    task_ms_total = Column(Float, nullable=True)
    task_ms_llm_total = Column(Float, nullable=True)
    task_ms_dom_extract = Column(Float, nullable=True)
    task_ms_dom_match = Column(Float, nullable=True)
    n_llm_calls = Column(Integer, nullable=True)
    avg_llm_call_ms = Column(Float, nullable=True)
    median_llm_call_ms = Column(Float, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint(
            "prelabelling_run_id",
            "filename",
            name="uq_prelabelling_run_tasks_run_filename",
        ),
        UniqueConstraint(
            "prelabelling_run_id",
            "label_studio_task_id",
            name="uq_prelabelling_run_tasks_run_task",
        ),
        CheckConstraint(
            "status IN ('pending', 'success', 'failed')",
            name="ck_prelabelling_run_tasks_status_values",
        ),
    )


class TaskGroundtruthAnnotation(Base):
    __tablename__ = "task_groundtruth_annotations"

    id = Column(Integer, primary_key=True)
    project = Column(Text, ForeignKey("projects.name"), nullable=False)
    label_studio_task_id = Column(Integer, nullable=False)
    filename = Column(Text, nullable=False)
    annotations = Column(JSONB, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "project",
            "label_studio_task_id",
            name="uq_task_groundtruth_annotation_project_task",
        ),
    )
