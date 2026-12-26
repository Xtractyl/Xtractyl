# worker_fhir/contracts/orchestrator.py
from pydantic import BaseModel, ConfigDict, Field, model_validator


class PlanCallbackRequest(BaseModel):
    job_id: int
    success: bool
    error: str | None = None
    candidates_found: int | None = Field(None, ge=0)
    sampling_seed: str | None = None
    identifiers: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _success_matches_content(self) -> "PlanCallbackRequest":
        if self.success and self.candidates_found is None:
            raise ValueError("a successful plan needs candidates_found")
        if not self.success and not self.error:
            raise ValueError("a failed plan needs an error")
        return self


class PlanCallbackResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: str
    continue_: bool = Field(alias="continue")


class FileCallbackRequest(BaseModel):
    job_id: int
    identifier: str = Field(..., min_length=1)
    success: bool
    error: str | None = None
    html_key: str | None = None
    html_hash: str | None = None
    fhir_json_key: str | None = None

    @model_validator(mode="after")
    def _success_matches_content(self) -> "FileCallbackRequest":
        if self.success and not (self.html_key and self.html_hash and self.fhir_json_key):
            raise ValueError("a successful file needs html_key, html_hash and fhir_json_key")
        if not self.success and not self.error:
            raise ValueError("a failed file needs an error")
        return self


class FileCallbackResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: str
    continue_: bool = Field(alias="continue")
