# orchestrator/api/routes/fhir.py

from domain.errors import InternalError, ValidationFailed
from domain.fhir import get_fhir_import_status, start_fhir_bundle_import
from domain.models.fhir import FhirImportStatusCommand, StartFhirBundleImportCommand
from flask import jsonify, request
from flask_pydantic_spec import Request, Response
from infrastructure.repository.fhir_import_repository import FhirImportRepository
from pydantic import ValidationError

from api.contracts.errors import ErrorResponse
from api.contracts.fhir import (
    FhirBundleImportRequest,
    FhirBundleImportResponse,
    FhirImportStatusResponse,
)


def register(app, spec, queue, session_factory):
    @app.route("/fhir/import/bundles", methods=["POST"])
    @spec.validate(
        body=Request(FhirBundleImportRequest),
        resp=Response(
            HTTP_200=FhirBundleImportResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
            HTTP_502=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_import_bundles():
        try:
            contract = FhirBundleImportRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = StartFhirBundleImportCommand.from_contract(
            project=contract.project,
            date_from=contract.date_from,
            date_to=contract.date_to,
            max_sample_size=contract.max_sample_size,
            min_sample_size=contract.min_sample_size,
        )
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = start_fhir_bundle_import(cmd, repo=repo, queue=queue)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = FhirBundleImportResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump()), 200

    @app.route("/fhir/status/<int:job_id>", methods=["GET"])
    @spec.validate(
        resp=Response(
            HTTP_200=FhirImportStatusResponse, HTTP_404=ErrorResponse, HTTP_500=ErrorResponse
        ),
        tags=["fhir"],
    )
    def fhir_import_status(job_id: int):
        cmd = FhirImportStatusCommand.from_contract(job_id=job_id)
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = get_fhir_import_status(cmd, repo=repo)
        finally:
            db.close()
        try:
            validated = FhirImportStatusResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump()), 200
