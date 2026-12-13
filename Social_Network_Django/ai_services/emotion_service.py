from ._core import AIUnavailable, core  # noqa: F401


def detect_emotions(text):
    """Post text -> list of {"label", "score"} (zero, one or several), using the saved labels and thresholds."""
    return core().predict_emotions(text)
