# orchestrator/api/contracts/fhir.py

import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class FhirBundleImportRequest(BaseModel):
    project: str
    query_key: str = Field(..., min_length=1)
    date_from: date
    date_to: date
    max_sample_size: int = Field(..., ge=1)
    min_sample_size: int = Field(1, ge=1)

    @field_validator("project")
    @classmethod
    def validate_project_name(cls, v: str) -> str:
        v = (v or "").strip()
        if len(v) < 3:
            raise ValueError("project name must be at least 3 characters")
        if not re.fullmatch(r"[A-Za-z0-9_]+", v):
            raise ValueError("project name may only contain letters, numbers, and underscores")
        return v

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to")
        return self

    @model_validator(mode="after")
    def validate_sample_bounds(self):
        if self.min_sample_size > self.max_sample_size:
            raise ValueError("min_sample_size must not exceed max_sample_size")
        return self


class FhirBundleImportResponse(BaseModel):
    job_id: int
    status: str


class FhirPlanCallbackRequest(BaseModel):
    job_id: int
    success: bool
    error: Optional[str] = None
    candidates_found: Optional[int] = Field(None, ge=0)
    sampling_seed: Optional[str] = None
    identifiers: list[str] = Field(default_factory=list)

    @field_validator("identifiers")
    @classmethod
    def validate_identifiers(cls, v: list[str]) -> list[str]:
        if any(identifier == "" for identifier in v):
            raise ValueError("identifiers must not contain an empty identifier")
        with_slash = [identifier for identifier in v if "/" in identifier]
        if with_slash:
            raise ValueError(f"identifiers must not contain '/': {', '.join(with_slash)}")
        if len(set(v)) != len(v):
            raise ValueError("identifiers must be unique")
        return v

    @model_validator(mode="after")
    def validate_successful_plan(self):
        if self.success:
            if self.candidates_found is None:
                raise ValueError("candidates_found is required if success is true")
            if len(self.identifiers) > self.candidates_found:
                raise ValueError("identifiers must not outnumber candidates_found")
        return self


class FhirPlanCallbackResponse(BaseModel):
    status: str
    continue_: bool = Field(alias="continue")


class FhirQuerySummary(BaseModel):
    key: str
    name: str
    description: str
    source: str


class FhirQueryListResponse(BaseModel):
    queries: list[FhirQuerySummary]


class FhirImportStatusResponse(BaseModel):
    job_id: int
    status: str
    query_key: str
    total_files: Optional[int] = None
    imported_files: int
    candidates_found: Optional[int] = None
    error: Optional[str] = None


class CancelFhirImportRequest(BaseModel):
    job_id: int


class CancelFhirImportResponse(BaseModel):
    job_id: int
    status: str


class DiscardFhirImportRequest(BaseModel):
    job_id: int


class DiscardFhirImportResponse(BaseModel):
    status: str
