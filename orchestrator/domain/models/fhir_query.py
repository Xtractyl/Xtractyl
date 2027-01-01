# orchestrator/domain/models/fhir_query.py
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FhirSearchParam(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)


class FhirQuery(BaseModel):
    """A predefined way to select documents on a FHIR server, chosen by its key."""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., pattern=r"^[a-z0-9_]+$")
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    source: Literal["fhir_html", "fhir_pdf"]
    resource_type: str = Field(..., min_length=1)
    date_field: str = Field(..., min_length=1)
    search_params: list[FhirSearchParam]
