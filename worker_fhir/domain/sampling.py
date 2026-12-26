# worker_fhir/domain/sampling.py
from __future__ import annotations

import hashlib

# Fixed for now, so the same candidates always give the same sample. It is reported with the
# plan and can later be passed in with the import request instead.
SAMPLING_SEED = "xtractyl"


def select_sample(identifiers: list[str], max_sample_size: int, seed: str) -> list[str]:
    """The same seed and the same identifiers always give the same sample, whatever the order
    in which the FHIR server delivered them. The result is sorted by identifier."""
    ranked = sorted(
        identifiers,
        key=lambda identifier: hashlib.sha256(f"{seed}:{identifier}".encode()).hexdigest(),
    )
    return sorted(ranked[:max_sample_size])


def draw_sample(
    identifiers: list[str], max_sample_size: int, seed: str = SAMPLING_SEED
) -> tuple[list[str], str | None]:
    """Returns the identifiers to import and the seed of the draw.

    If not more candidates were found than allowed, all of them are imported, nothing is
    drawn and there is no seed.
    """
    if len(identifiers) <= max_sample_size:
        return sorted(identifiers), None
    return select_sample(identifiers, max_sample_size, seed), seed
