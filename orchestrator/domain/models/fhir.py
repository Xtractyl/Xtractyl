# orchestrator/domain/models/fhir.py

from datetime import date

from pydantic import BaseModel, ValidationError

from domain.errors import ValidationFailed


class StartFhirImportCommand(BaseModel):
    project: str
    query_key: str
    date_from: date
    date_to: date
    max_sample_size: int
    min_sample_size: int

    @classmethod
    def from_contract(
        cls,
        project: str,
        query_key: str,
        date_from: date,
        date_to: date,
        max_sample_size: int,
        min_sample_size: int,
    ):
        try:
            return cls(
                project=project,
                query_key=query_key,
                date_from=date_from,
                date_to=date_to,
                max_sample_size=max_sample_size,
                min_sample_size=min_sample_size,
            )
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )


class FhirImportStatusCommand(BaseModel):
    job_id: int

    @classmethod
    def from_contract(cls, job_id: int):
        try:
            return cls(job_id=job_id)
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )


class FhirPlanCallbackCommand(BaseModel):
    job_id: int
    success: bool
    error: str | None = None
    candidates_found: int | None = None
    sampling_seed: str | None = None
    identifiers: list[str]

    @classmethod
    def from_contract(
        cls,
        job_id: int,
        success: bool,
        error: str | None,
        candidates_found: int | None,
        sampling_seed: str | None,
        identifiers: list[str],
    ):
        try:
            return cls(
                job_id=job_id,
                success=success,
                error=error,
                candidates_found=candidates_found,
                sampling_seed=sampling_seed,
                identifiers=identifiers,
            )
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )


class FhirFileCallbackCommand(BaseModel):
    job_id: int
    identifier: str
    success: bool
    error: str | None = None
    html_key: str | None = None
    html_hash: str | None = None
    fhir_json_key: str | None = None

    @classmethod
    def from_contract(
        cls,
        job_id: int,
        identifier: str,
        success: bool,
        error: str | None,
        html_key: str | None,
        html_hash: str | None,
        fhir_json_key: str | None,
    ):
        try:
            return cls(
                job_id=job_id,
                identifier=identifier,
                success=success,
                error=error,
                html_key=html_key,
                html_hash=html_hash,
                fhir_json_key=fhir_json_key,
            )
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )


class CancelFhirImportCommand(BaseModel):
    job_id: int

    @classmethod
    def from_contract(cls, job_id: int):
        try:
            return cls(job_id=job_id)
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )


class DiscardFhirImportCommand(BaseModel):
    job_id: int

    @classmethod
    def from_contract(cls, job_id: int):
        try:
            return cls(job_id=job_id)
        except ValidationError as e:
            raise ValidationFailed(
                code="INVALID_COMMAND", message="Invalid command payload.", details=e.errors()
            )
