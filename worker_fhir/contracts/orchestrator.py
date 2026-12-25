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
