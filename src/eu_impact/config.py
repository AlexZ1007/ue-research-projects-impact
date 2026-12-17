"""Load pilot config and project paths."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PERSON = os.environ.get("EU_IMPACT_PERSON", "")
if PERSON and PERSON not in {"1", "2", "3"}:
    raise ValueError("EU_IMPACT_PERSON must be 1, 2 or 3")
RUN_DATA = DATA / "runs" / f"worker-{PERSON}" if PERSON else DATA
RAW = RUN_DATA / "raw"
INTERIM = RUN_DATA / "interim"
PROCESSED = RUN_DATA / "processed"
CONFIG_PATH = ROOT / "config" / "pilot.yaml"

load_dotenv(ROOT / ".env")


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def mailto() -> str:
    return os.environ.get("OPENALEX_MAILTO", "").strip()


def openalex_api_key() -> str:
    return os.environ.get("OPENALEX_API_KEY", "").strip()
