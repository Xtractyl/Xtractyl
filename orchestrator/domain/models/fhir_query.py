# orchestrator/domain/models/fhir_query.py

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PLACEHOLDER_DATE_FROM = "date_from"
PLACEHOLDER_DATE_TO_EXCLUSIVE = "date_to_exclusive"
PLACEHOLDERS = frozenset({PLACEHOLDER_DATE_FROM, PLACEHOLDER_DATE_TO_EXCLUSIVE})

_PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]*)\}")


def placeholders_in(value: str) -> set[str]:
    return set(_PLACEHOLDER_PATTERN.findall(value))


class FhirSearchParam(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    value: str

    @field_validator("value")
    @classmethod
    def validate_placeholders(cls, v: str) -> str:
        unknown = placeholders_in(v) - PLACEHOLDERS
        if unknown:
            raise ValueError(f"unknown placeholder(s): {sorted(unknown)}")
        remainder = _PLACEHOLDER_PATTERN.sub("", v)
        if "{" in remainder or "}" in remainder:
            raise ValueError("unbalanced braces in value")
        return v


class FhirQuery(BaseModel):
    """A predefined way to select documents on a FHIR server, chosen by its key."""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., pattern=r"^[a-z0-9_]+$")
    name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    source: Literal["fhir_html", "fhir_pdf"]
    resource_type: str = Field(..., min_length=1)
    search_params: list[FhirSearchParam]

    @model_validator(mode="after")
    def validate_time_window_is_used(self):
        used = set()
        for param in self.search_params:
            used |= placeholders_in(param.value)
        missing = PLACEHOLDERS - used
        if missing:
            raise ValueError(
                f"search_params must use the placeholder(s) {sorted(missing)}, "
                "otherwise the requested period would be ignored"
            )
        return self
