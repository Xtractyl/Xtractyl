# orchestrator/api/request_validation.py
from domain.errors import ValidationFailed


def raise_validation_failed(request, response, req_validation_error, instance):
    """spec's `before` hook: called for every request, before spec would answer itself.
    necessary to make spec use our error format.
    """
    if req_validation_error is None:
        return
    raise ValidationFailed(
        code="VALIDATION_FAILED",
        message="Invalid request payload.",
        details=req_validation_error.errors(),
    )
