"""
Reusable inference module for the Social Network AI project.

Used by the training notebook (so preprocessing is identical in training and
inference) and copied into the Django app (ai_services/predict.py).

Artifact layout (one folder per task under MODELS_DIR):
    emotion/        model.joblib  vectorizer.joblib  labels.json  thresholds.json  metadata.json
    sentiment/      model.joblib  vectorizer.joblib  labels.json  metadata.json
    cyberbullying/  model.joblib  vectorizer.joblib  labels.json  threshold.json   metadata.json

Only load artifacts from trusted local directories: joblib files are pickles.
"""
from __future__ import annotations

import html
import json
import math
import os
import re
import threading
from pathlib import Path

import joblib
import numpy as np

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
_DEFAULT_DIR = Path(__file__).resolve().parent.parent / "models"
MODELS_DIR = Path(os.environ.get("SOCIAL_AI_MODELS_DIR", _DEFAULT_DIR))

_cache: dict[str, dict] = {}
_lock = threading.Lock()


class ModelNotAvailableError(RuntimeError):
    """Raised when a saved artifact is missing or cannot be loaded."""


def configure(models_dir) -> None:
    """Point the module at a different artifact directory and clear the cache."""
    global MODELS_DIR
    with _lock:
        MODELS_DIR = Path(models_dir)
        _cache.clear()


# --------------------------------------------------------------------------- #
# Preprocessing (single source of truth for training AND inference)
# --------------------------------------------------------------------------- #
_URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MENTION_RE = re.compile(r"@\w+")
_WS_RE = re.compile(r"\s+")


def clean_text(text) -> str:
    """Light-touch cleaning.

    Removes URLs / HTML, maps @mentions to a token, normalises whitespace and
    lowercases. Deliberately KEEPS punctuation (! ? ...), emoticons/emoji and
    negations ("not", "n't") because they carry emotion/sentiment signal.
    """
    if text is None or (isinstance(text, float) and math.isnan(text)):
        return ""
    text = html.unescape(str(text))
    text = _HTML_TAG_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    text = _MENTION_RE.sub("@user", text)
    text = _WS_RE.sub(" ", text).strip().lower()
    return text


# --------------------------------------------------------------------------- #
# Artifact loading
# --------------------------------------------------------------------------- #
_FILES = {
    "emotion": ["model.joblib", "vectorizer.joblib", "labels.json", "thresholds.json"],
    "sentiment": ["model.joblib", "vectorizer.joblib", "labels.json"],
    "cyberbullying": ["model.joblib", "vectorizer.joblib", "labels.json", "threshold.json"],
}


def _read_json(path: Path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _load(task: str) -> dict:
    with _lock:
        if task in _cache:
            return _cache[task]
        folder = Path(MODELS_DIR) / task
        missing = [f for f in _FILES[task] if not (folder / f).is_file()]
        if missing:
            raise ModelNotAvailableError(
                f"The {task} model is not available: missing {', '.join(missing)} in {folder}. "
                "Train it with Social_Network_AI_Model_Training.ipynb and copy the artifacts here."
            )
        try:
            bundle = {
                "model": joblib.load(folder / "model.joblib"),
                "vectorizer": joblib.load(folder / "vectorizer.joblib"),
                "labels": _read_json(folder / "labels.json"),
            }
            if task == "emotion":
                bundle["thresholds"] = _read_json(folder / "thresholds.json")
            if task == "cyberbullying":
                bundle["threshold"] = _read_json(folder / "threshold.json")
            meta = folder / "metadata.json"
            bundle["metadata"] = _read_json(meta) if meta.is_file() else {}
        except Exception as exc:  # corrupt / incompatible pickle
            raise ModelNotAvailableError(f"Could not load the {task} model from {folder}: {exc}") from exc
        _cache[task] = bundle
        return bundle


def model_status() -> dict:
    """Return {task: True/False} availability without raising."""
    out = {}
    for task in _FILES:
        try:
            _load(task)
            out[task] = True
        except ModelNotAvailableError:
            out[task] = False
    return out


def _proba(model, X) -> np.ndarray:
    """Class probabilities; falls back to softmax(decision_function) if uncalibrated."""
    if hasattr(model, "predict_proba"):
        return np.asarray(model.predict_proba(X))
    scores = np.asarray(model.decision_function(X))
    if scores.ndim == 1:
        p1 = 1.0 / (1.0 + np.exp(-scores))
        return np.vstack([1 - p1, p1]).T
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def multilabel_scores(model, X) -> np.ndarray:
    """(n_samples, n_labels) scores in [0, 1] for any scikit-learn multi-label model.

    Uses predict_proba when available (OneVsRest, ClassifierChain, native
    multi-output forests); otherwise sigmoid(decision_function), which is
    uncalibrated but monotonic, so the saved per-label thresholds still apply.
    """
    if hasattr(model, "predict_proba"):
        p = model.predict_proba(X)
        if isinstance(p, list):  # multi-output estimators return one (n,2) array per label
            return np.column_stack([a[:, 1] if a.shape[1] > 1 else a[:, 0] for a in p])
        return np.asarray(p)
    d = np.asarray(model.decision_function(X))
    return 1.0 / (1.0 + np.exp(-d))


# --------------------------------------------------------------------------- #
# Public inference functions
# --------------------------------------------------------------------------- #
def predict_emotions(text: str, return_all: bool = False) -> list[dict]:
    """Multi-label emotion detection.

    Returns a list of {"label": str, "score": float} for every emotion whose
    probability meets that emotion's saved threshold, highest score first.
    The list can be empty (no emotion above threshold) or hold several labels;
    a single label is never forced. With return_all=True every label is
    returned with its score and a "predicted" flag.
    """
    b = _load("emotion")
    cleaned = clean_text(text)
    if not cleaned:
        return []
    X = b["vectorizer"].transform([cleaned])
    probs = multilabel_scores(b["model"], X)[0]
    labels = b["labels"]
    thr = b["thresholds"]
    default = thr.get("default", 0.5)
    per_label = thr.get("per_label", {})
    rows = []
    for lab, p in zip(labels, probs):
        t = per_label.get(lab, default)
        rows.append({"label": lab, "score": float(p), "predicted": bool(p >= t)})
    rows.sort(key=lambda r: r["score"], reverse=True)
    if return_all:
        return rows
    return [{"label": r["label"], "score": r["score"]} for r in rows if r["predicted"]]


def predict_sentiment(text: str) -> dict:
    """Three-class sentiment. Returns {"label", "score"} (score = class probability)."""
    b = _load("sentiment")
    cleaned = clean_text(text)
    if not cleaned:
        raise ValueError("Cannot analyse empty text.")
    X = b["vectorizer"].transform([cleaned])
    probs = _proba(b["model"], X)[0]
    idx = int(np.argmax(probs))
    classes = list(b["model"].classes_) if hasattr(b["model"], "classes_") else None
    labels = b["labels"]  # {"0": "Negative", ...} or list aligned with classes
    key = classes[idx] if classes is not None else idx
    if isinstance(labels, dict):
        label = labels.get(str(key), labels.get(key, str(key)))
    else:
        label = labels[idx]
    return {"label": str(label), "score": float(probs[idx])}


def predict_cyberbullying(text: str) -> dict:
    """Binary moderation flag. Returns {"label": "Flagged"|"Safe", "score", "threshold"}.

    score = predicted probability of the positive (cyberbullying) class.
    Flagged when score >= the saved threshold. Advisory only: for admin review.
    """
    b = _load("cyberbullying")
    cleaned = clean_text(text)
    if not cleaned:
        raise ValueError("Cannot analyse empty text.")
    X = b["vectorizer"].transform([cleaned])
    probs = _proba(b["model"], X)[0]
    pos_idx = int(b["labels"].get("positive_index", 1))
    score = float(probs[pos_idx])
    thr = float(b["threshold"]["threshold"])
    return {
        "label": b["labels"].get("flagged_name", "Flagged") if score >= thr else b["labels"].get("safe_name", "Safe"),
        "score": score,
        "threshold": thr,
    }


if __name__ == "__main__":  # quick manual check after training
    import sys
    sample = " ".join(sys.argv[1:]) or "I am so excited but also a little scared!"
    print("emotions     :", predict_emotions(sample))
    print("sentiment    :", predict_sentiment(sample))
    print("cyberbullying:", predict_cyberbullying(sample))
