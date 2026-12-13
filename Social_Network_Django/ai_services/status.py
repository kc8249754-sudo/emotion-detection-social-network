from ._core import core


def artifact_status():
    return core().model_status()
