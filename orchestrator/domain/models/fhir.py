# orchestrator/domain/models/fhir.py

from datetime import date

from pydantic import BaseModel, ValidationError

from domain.errors import ValidationFailed


class StartFhirBundleImportCommand(BaseModel):
    project: str
    date_from: date
    date_to: date
    max_sample_size: int
    min_sample_size: int

    @classmethod
    def from_contract(
        cls,
        project: str,
        date_from: date,
        date_to: date,
        max_sample_size: int,
        min_sample_size: int,
    ):
        try:
            return cls(
                project=project,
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
