"""Helpers for tests ONLY: build tiny scikit-learn artifacts in the exact layout the notebook exports.

These stub models exist so the Django code paths (multi-label output, thresholds, label mappings,
moderation flag, chart counts ...) can be tested without the real trained models. They are never
used at runtime and must not be mistaken for real predictions.
"""
import json
import tempfile
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

from .predict import clean_text

TOKEN_PATTERN = r"(?u)[\w']+|[!?]+"


def _vec(texts):
    v = TfidfVectorizer(token_pattern=TOKEN_PATTERN, ngram_range=(1, 2), lowercase=False)
    return v, v.fit_transform([clean_text(t) for t in texts])


def build_stub_artifacts(root=None):
    root = Path(root or tempfile.mkdtemp(prefix="ai_stub_"))
    # ---- emotion (multi-label: joy / fear / anger) ----
    labels = ["joy", "fear", "anger"]
    texts = ["so happy and excited", "scared and terrified", "furious and angry", "excited but scared", "happy happy joy",
             "angry and scared", "wonderful happy day", "afraid of the dark", "i hate this angry rant", "joy and fear mixed excited scared"] * 3
    Y = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 0], [0, 1, 1], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0]] * 3)
    v, X = _vec(texts)
    m = OneVsRestClassifier(LogisticRegression(C=10, max_iter=500)).fit(X, Y)
    d = root / "emotion"; d.mkdir(parents=True, exist_ok=True)
    joblib.dump(m, d / "model.joblib"); joblib.dump(v, d / "vectorizer.joblib")
    (d / "labels.json").write_text(json.dumps(labels))
    (d / "thresholds.json").write_text(json.dumps({"default": 0.5, "per_label": {"fear": 0.4}, "strategy": "test stub"}))
    (d / "metadata.json").write_text(json.dumps({"model_name": "STUB emotion", "test_metrics": {"f1_macro": 0.5}}))
    # ---- sentiment (0 negative, 1 neutral, 2 positive) ----
    st = ["i love this great wonderful", "awful terrible hate this", "it is a table on the floor", "great amazing love", "bad horrible worst",
          "the meeting is at noon", "lovely brilliant good", "disgusting poor hate", "a chair in the room"] * 4
    sy = np.array([2, 0, 1, 2, 0, 1, 2, 0, 1] * 4)
    v, X = _vec(st)
    m = LogisticRegression(C=10, max_iter=500).fit(X, sy)
    d = root / "sentiment"; d.mkdir(exist_ok=True)
    joblib.dump(m, d / "model.joblib"); joblib.dump(v, d / "vectorizer.joblib")
    (d / "labels.json").write_text(json.dumps({"0": "Negative", "1": "Neutral", "2": "Positive"}))
    (d / "metadata.json").write_text(json.dumps({"model_name": "STUB sentiment", "test_metrics": {"f1_macro": 0.5}}))
    # ---- cyberbullying ----
    ct = ["you are stupid and ugly loser", "nobody likes you idiot", "have a nice day friend", "lovely weather today", "shut up you worthless fool",
          "see you at lunch", "i will hurt you loser", "great job on the project",
          "so happy and excited but also scared and terrified", "happy excited scared"] * 5
    cy = np.array([1, 1, 0, 0, 1, 0, 1, 0, 0, 0] * 5)
    v, X = _vec(ct)
    m = LogisticRegression(C=10, max_iter=500).fit(X, cy)
    d = root / "cyberbullying"; d.mkdir(exist_ok=True)
    joblib.dump(m, d / "model.joblib"); joblib.dump(v, d / "vectorizer.joblib")
    (d / "labels.json").write_text(json.dumps({"positive_index": 1, "flagged_name": "Flagged", "safe_name": "Safe"}))
    (d / "threshold.json").write_text(json.dumps({"threshold": 0.5}))
    (d / "metadata.json").write_text(json.dumps({"model_name": "STUB cyberbullying", "test_metrics": {"f1": 0.5}}))
    return root
