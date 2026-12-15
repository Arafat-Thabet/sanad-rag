from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version


def get_version() -> str:
    try:
        return version("sanad-rag")
    except PackageNotFoundError:
        return "0.0.0"