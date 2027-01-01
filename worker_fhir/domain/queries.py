# worker_fhir/domain/queries.py
from __future__ import annotations

from datetime import date, timedelta

from contracts.jobs import Query


def build_search_params(query: Query, date_from: date, date_to: date) -> list[tuple[str, str]]:
    """The fixed filters of the query, followed by the requested period (both days included)."""
    day_after_date_to = date_to + timedelta(days=1)
    params = [(param.name, param.value) for param in query.search_params]
    params.append((query.date_param, f"ge{date_from.isoformat()}"))
    params.append((query.date_param, f"lt{day_after_date_to.isoformat()}"))
    return params
