"""Pre-registered applicability score for H4 (docs/preregistration.md §3, method §4)."""
from __future__ import annotations

from drift.mfr import entity_types


def receptacle_jaccard(memory_first_obs: str, current_first_obs: str) -> float:
    """Jaccard overlap of entity types in the two games' first observations. In ALFWorld
    the first observation lists the room's receptacles, so this is receptacle-type overlap."""
    a, b = entity_types(memory_first_obs), entity_types(current_first_obs)
    return len(a & b) / len(a | b) if a | b else 0.0
