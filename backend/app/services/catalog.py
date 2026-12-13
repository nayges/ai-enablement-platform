"""Reference catalogs loaded from sample-data/ (cached)."""
import json
from functools import lru_cache
from pathlib import Path

from ..config import get_settings


def _load(name: str) -> dict:
    base = Path(get_settings().sample_data_dir)
    if not base.is_absolute():
        base = (Path(__file__).resolve().parents[2] / base).resolve()
    return json.loads((base / name).read_text(encoding="utf-8"))


@lru_cache
def questionnaire() -> dict:
    return _load("readiness_questionnaire.json")


@lru_cache
def policies() -> dict:
    return _load("guardrail_policies.json")


@lru_cache
def skills() -> dict:
    return _load("skills_catalog.json")


def clear() -> None:
    questionnaire.cache_clear()
    policies.cache_clear()
    skills.cache_clear()
