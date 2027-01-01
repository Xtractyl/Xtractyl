# worker_fhir/contracts/jobs.py
from datetime import date

from pydantic import BaseModel, Field


class SearchParam(BaseModel):
    name: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)


class Query(BaseModel):
    """The part of the query definition the worker needs to search the FHIR server."""

    key: str = Field(..., min_length=1)
    resource_type: str = Field(..., min_length=1)
    date_field: str = Field(..., min_length=1)
    search_params: list[SearchParam]


class JobPayload(BaseModel):
    job_id: int
    project: str = Field(..., min_length=1)
    date_from: date
    date_to: date
    max_sample_size: int = Field(..., ge=1)
    min_sample_size: int = Field(..., ge=1)
    query: Query
