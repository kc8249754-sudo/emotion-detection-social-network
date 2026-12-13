from ._core import AIUnavailable, core  # noqa: F401


def check_cyberbullying(text):
    """Post text -> {"label": Safe|Flagged, "score": float, "threshold": float}. Cyberbullying model only (advisory)."""
    return core().predict_cyberbullying(text)
