# worker_fhir/domain/html_builder.py
from __future__ import annotations

from html import escape

from domain.errors import DomainError

HTML_BUILDER_VERSION = 1


def build_html_from_document_bundle(bundle: dict) -> str:
    """The HTML of a document bundle: the title and the sections (title and narrative) of its
    Composition. All other resources of the bundle only stay in the raw FHIR JSON."""
    composition = _composition(bundle)
    title = composition.get("title")
    language = composition.get("language")
    html_tag = f'<html lang="{escape(language)}">' if language else "<html>"
    lines = ["<!DOCTYPE html>", html_tag, "<head>", '<meta charset="utf-8">']
    if title:
        lines.append(f"<title>{escape(title)}</title>")
    lines += ["</head>", "<body>"]
    if title:
        lines.append(f"<h1>{escape(title)}</h1>")
    lines += _sections(composition.get("section") or [], level=2)
    lines += ["</body>", "</html>"]
    return "\n".join(lines) + "\n"


def _composition(bundle: dict) -> dict:
    # The first entry of a FHIR document is its Composition.
    entries = bundle.get("entry") or []
    resource = entries[0].get("resource") if entries else None
    if not isinstance(resource, dict) or resource.get("resourceType") != "Composition":
        raise DomainError(
            code="FHIR_COMPOSITION_MISSING",
            message="The first entry of the document bundle is not a Composition.",
        )
    return resource


def _sections(sections: list[dict], level: int) -> list[str]:
    lines: list[str] = []
    for section in sections:
        title = section.get("title")
        if title:
            lines.append(f"<h{min(level, 6)}>{escape(title)}</h{min(level, 6)}>")
        div = (section.get("text") or {}).get("div")
        if div:
            lines.append(div)
        lines += _sections(section.get("section") or [], level + 1)
    return lines
