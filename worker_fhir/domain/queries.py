# worker_fhir/domain/queries.py
from __future__ import annotations

import re
from datetime import date, timedelta

from contracts.jobs import SearchParam

from domain.errors import DomainError

_PLACEHOLDER = re.compile(r"\{[^{}]*\}")


def build_search_params(
    search_params: list[SearchParam], date_from: date, date_to: date
) -> list[tuple[str, str]]:
    """The search parameters of a query definition with the placeholders filled in.

    {date_from} is the first day, {date_to_exclusive} the day after the last one, so the
    requested days are a half-open interval. The parameters keep their order and nothing is
    added, the query is exactly what the definition says.
    """
    values = {
        "date_from": date_from.isoformat(),
        "date_to_exclusive": (date_to + timedelta(days=1)).isoformat(),
    }
    params: list[tuple[str, str]] = []
    for param in search_params:
        value = param.value
        for name, replacement in values.items():
            value = value.replace("{" + name + "}", replacement)
        if _PLACEHOLDER.search(value):
            raise DomainError(
                code="FHIR_QUERY_PLACEHOLDER_UNKNOWN",
                message=f"Search parameter '{param.name}' contains an unknown placeholder.",
            )
        params.append((param.name, value))
    return params
