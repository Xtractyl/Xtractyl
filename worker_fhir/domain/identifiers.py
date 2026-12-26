# worker_fhir/domain/identifiers.py
from __future__ import annotations

from domain.errors import DomainError


def extract_identifier(bundle: dict) -> str:
    """Bundle.identifier.value of a document bundle, exactly as the FHIR server delivers it."""
    identifier = bundle.get("identifier")
    value = identifier.get("value") if isinstance(identifier, dict) else None
    if not isinstance(value, str) or not value:
        raise DomainError(
            code="FHIR_IDENTIFIER_MISSING",
            message=f"Document bundle '{bundle.get('id')}' has no identifier.value.",
        )
    return value


def to_file_identifier(value: str) -> str:
    """The identifier as the orchestrator knows it (and as the file name): ':' becomes '_'.

    'urn:uuid:bf6f...' thus becomes 'urn_uuid_bf6f...'. Nothing else is changed.
    """
    file_identifier = value.replace(":", "_")
    if "/" in file_identifier:
        raise DomainError(
            code="FHIR_IDENTIFIER_INVALID",
            message=f"Identifier '{value}' contains '/' and cannot be used as a file name.",
        )
    return file_identifier


def map_file_identifiers(values: list[str]) -> dict[str, str]:
    """Maps every file identifier to the original identifier (needed to search the FHIR server).

    Raises if two documents end up with the same file identifier (also if they share an
    identifier on the server), nothing is renamed or skipped.
    """
    mapping: dict[str, str] = {}
    for value in values:
        file_identifier = to_file_identifier(value)
        if file_identifier in mapping:
            raise DomainError(
                code="FHIR_IDENTIFIER_COLLISION",
                message=(
                    f"Identifiers '{mapping[file_identifier]}' and '{value}' "
                    f"both result in the file identifier '{file_identifier}'."
                ),
            )
        mapping[file_identifier] = value
    return mapping
