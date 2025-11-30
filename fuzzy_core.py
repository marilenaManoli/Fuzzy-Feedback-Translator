import numpy as np
import matplotlib.pyplot as plt


def triangular(x, a, b, c):
    return np.maximum(np.minimum((x - a) / (b - a), (c - x) / (c - b)), 0)


def left_shoulder(x, a, b, c):
    return np.where(
        x <= a, 1,
        np.where(
            x >= c, 0,
            np.maximum((c - x) / (c - b), 0)
        )
    )


def right_shoulder(x, a, b, c):
    return np.where(
        x <= a, 0,
        np.where(
            x >= c, 1,
            np.maximum((x - a) / (b - a), 0)
        )
    )


def representative_value(term_def, domain):
    """
    Given a fuzzy linguistic term definition and its domain,
    return a single representative numeric value.

    For triangular sets we take the peak (b),
    for shoulder sets we use the midpoint of (b, c) as a simple heuristic.
    """
    t = term_def["type"]
    a, b, c = term_def["params"]
    if t == "triangular":
        return b
    elif t in ("left_shoulder", "right_shoulder"):
        return (b + c) / 2  # heuristic
    else:
        # CHANGED: add a simple fallback so we don't crash on unknown types
        return (domain[0] + domain[1]) / 2


def quantifier_to_percent(q_def):
    low, high = q_def["range"]
    return (low + high) / 2


# CHANGED: added `threshold=None` parameter to match how app.py calls this
def plot_membership(term_name, term_def, domain, threshold=None):
    """
    Plot the membership function of a fuzzy term over its domain.
    Optionally draw a vertical line at the given threshold value.
    """
    xs = np.linspace(domain[0], domain[1], 200)

    t = term_def["type"]
    if t == "triangular":
        ys = triangular(xs, *term_def["params"])
    elif t == "left_shoulder":
        ys = left_shoulder(xs, *term_def["params"])
    elif t == "right_shoulder":
        ys = right_shoulder(xs, *term_def["params"])
    else:
        # CHANGED: fallback to zero membership for unknown types
        ys = np.zeros_like(xs)

    fig, ax = plt.subplots()
    ax.plot(xs, ys)

    # CHANGED: use the new `threshold` parameter safely
    if threshold is not None:
        ax.axvline(threshold, linestyle="--")

    ax.set_xlabel("Domain")
    ax.set_ylabel("Membership")
    ax.set_title(f"Fuzzy set: {term_name}")
    return fig

def map_term_to_variable(category: str, term: str):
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
