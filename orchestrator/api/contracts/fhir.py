# orchestrator/api/contracts/fhir.py

import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class FhirBundleImportRequest(BaseModel):
    project: str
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


class FhirImportStatusResponse(BaseModel):
    job_id: int
    status: str
    total_files: Optional[int] = None
    imported_files: int
    candidates_found: Optional[int] = None
    error: Optional[str] = None
