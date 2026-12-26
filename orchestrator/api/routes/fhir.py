# orchestrator/api/routes/fhir.py

from domain.errors import InternalError, ValidationFailed
from domain.fhir import (
    cancel_fhir_import,
    discard_fhir_import,
    get_fhir_import_status,
    handle_fhir_file_callback,
    handle_fhir_plan_callback,
    list_fhir_queries,
    start_fhir_import,
)
from domain.models.fhir import (
    CancelFhirImportCommand,
    DiscardFhirImportCommand,
    FhirFileCallbackCommand,
    FhirImportStatusCommand,
    FhirPlanCallbackCommand,
    StartFhirImportCommand,
)
from flask import jsonify, request
from flask_pydantic_spec import Request, Response
from infrastructure.repository.fhir_import_repository import FhirImportRepository
from infrastructure.repository.project_repository import ProjectRepository
from pydantic import ValidationError

from api.contracts.errors import ErrorResponse
from api.contracts.fhir import (
    CancelFhirImportRequest,
    CancelFhirImportResponse,
    DiscardFhirImportRequest,
    DiscardFhirImportResponse,
    FhirFileCallbackRequest,
    FhirFileCallbackResponse,
    FhirImportRequest,
    FhirImportResponse,
    FhirImportStatusResponse,
    FhirPlanCallbackRequest,
    FhirPlanCallbackResponse,
    FhirQueryListResponse,
)


def register(app, spec, storage, queue, registry, session_factory):
    @app.route("/fhir/queries", methods=["GET"])
    @spec.validate(
        resp=Response(HTTP_200=FhirQueryListResponse, HTTP_500=ErrorResponse),
        tags=["fhir"],
    )
    def fhir_queries():
        result = list_fhir_queries(registry)
        try:
            validated = FhirQueryListResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump()), 200

    @app.route("/fhir/import", methods=["POST"])
    @spec.validate(
        body=Request(FhirImportRequest),
        resp=Response(
            HTTP_200=FhirImportResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
            HTTP_502=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_import():
        try:
            contract = FhirImportRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = StartFhirImportCommand.from_contract(
            project=contract.project,
            query_key=contract.query_key,
            date_from=contract.date_from,
            date_to=contract.date_to,
            max_sample_size=contract.max_sample_size,
            min_sample_size=contract.min_sample_size,
        )
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = start_fhir_import(cmd, repo=repo, queue=queue, registry=registry)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = FhirImportResponse.model_validate(result)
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

    @app.route("/fhir/callback/plan", methods=["POST"])
    @spec.validate(
        body=Request(FhirPlanCallbackRequest),
        resp=Response(
            HTTP_200=FhirPlanCallbackResponse,
            HTTP_404=ErrorResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_plan_callback():
        try:
            contract = FhirPlanCallbackRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = FhirPlanCallbackCommand.from_contract(
            job_id=contract.job_id,
            success=contract.success,
            error=contract.error,
            candidates_found=contract.candidates_found,
            sampling_seed=contract.sampling_seed,
            identifiers=contract.identifiers,
        )
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = handle_fhir_plan_callback(cmd, repo=repo)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = FhirPlanCallbackResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump(by_alias=True)), 200

    @app.route("/fhir/callback/file", methods=["POST"])
    @spec.validate(
        body=Request(FhirFileCallbackRequest),
        resp=Response(
            HTTP_200=FhirFileCallbackResponse,
            HTTP_404=ErrorResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_file_callback():
        try:
            contract = FhirFileCallbackRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = FhirFileCallbackCommand.from_contract(
            job_id=contract.job_id,
            identifier=contract.identifier,
            success=contract.success,
            error=contract.error,
            html_key=contract.html_key,
            html_hash=contract.html_hash,
            fhir_json_key=contract.fhir_json_key,
        )
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            project_repo = ProjectRepository(db)
            result = handle_fhir_file_callback(cmd, repo=repo, project_repo=project_repo)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = FhirFileCallbackResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump(by_alias=True)), 200

    @app.route("/fhir/cancel", methods=["POST"])
    @spec.validate(
        body=Request(CancelFhirImportRequest),
        resp=Response(
            HTTP_200=CancelFhirImportResponse,
            HTTP_404=ErrorResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_cancel():
        try:
            contract = CancelFhirImportRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = CancelFhirImportCommand.from_contract(job_id=contract.job_id)
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = cancel_fhir_import(cmd, repo=repo)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = CancelFhirImportResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump()), 200

    @app.route("/fhir/discard", methods=["POST"])
    @spec.validate(
        body=Request(DiscardFhirImportRequest),
        resp=Response(
            HTTP_200=DiscardFhirImportResponse,
            HTTP_409=ErrorResponse,
            HTTP_422=ErrorResponse,
            HTTP_500=ErrorResponse,
        ),
        tags=["fhir"],
    )
    def fhir_discard():
        try:
            contract = DiscardFhirImportRequest.model_validate(request.get_json(silent=True) or {})
        except ValidationError as e:
            raise ValidationFailed(
                code="VALIDATION_FAILED",
                message="Invalid request payload.",
                details=e.errors(),
            )
        cmd = DiscardFhirImportCommand.from_contract(job_id=contract.job_id)
        db = session_factory()
        try:
            repo = FhirImportRepository(db)
            result = discard_fhir_import(cmd, repo=repo, storage=storage)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        try:
            validated = DiscardFhirImportResponse.model_validate(result)
        except ValidationError as e:
            raise InternalError(
                code="RESPONSE_CONTRACT_VIOLATED",
                message="Internal response did not match expected schema.",
                meta={"details": e.errors()},
            )
        return jsonify(validated.model_dump()), 200
