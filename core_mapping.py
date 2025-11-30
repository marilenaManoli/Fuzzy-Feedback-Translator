
"""
Shared mapping logic between the Streamlit app and offline analysis.
"""

from typing import Optional, Tuple


def map_term_to_variable(category: str, term: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Map a detected word like 'crowded' or 'dim' to
    (linguistic variable name, lexicon term key).

    Returns (None, None) if the term is not supported.
    """
    if term is None:
        return None, None

    term = term.lower()

    if category == "transport":
        if term in ("crowded", "full", "packed", "overcrowded"):
            return "occupancy", "high"
        if term in ("late", "delayed"):
            return "punctuality", "late"
        if term in ("on time", "on-time", "punctual"):
            return "punctuality", "on_time"

    elif category == "lighting":
        if term in ("dim", "dark"):
            return "brightness", "dim"
        if term in ("bright", "too bright"):
            return "brightness", "bright"

    elif category == "waste":
        if term in ("irregular", "unreliable"):
            return "schedule_compliance", "irregular"
        if term in ("regular", "consistent"):
            return "schedule_compliance", "regular"

    return None, None
