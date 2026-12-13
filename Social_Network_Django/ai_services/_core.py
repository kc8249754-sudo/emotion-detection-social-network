"""Binds the shared inference module (predict.py, identical to the notebook's) to Django settings."""
from django.conf import settings

from . import predict
from .predict import ModelNotAvailableError  # re-exported

AIUnavailable = ModelNotAvailableError


def core():
    if str(predict.MODELS_DIR) != str(settings.AI_ARTIFACTS_DIR):
        predict.configure(settings.AI_ARTIFACTS_DIR)
    return predict
