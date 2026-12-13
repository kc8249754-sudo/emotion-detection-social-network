from ._core import AIUnavailable, core  # noqa: F401


def analyze_sentiment(text):
    """Comment text -> {"label": Positive|Negative|Neutral, "score": float}. Sentiment model only."""
    return core().predict_sentiment(text)
