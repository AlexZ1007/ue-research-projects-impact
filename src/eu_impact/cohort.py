"""Deterministic three-way partition of the IT research cohort."""
from __future__ import annotations

import hashlib
import re
import zipfile
from pathlib import Path

import pandas as pd

WORKERS = 3
# Match taxonomy terms, not standalone abbreviations like AI or IT.
IT_TERMS = (
    "computer science", "computer and information science", "informatics", "computing", "computer engineering", "information technolog",
    "information and communication technolog", "information system", "information security",
    "software", "artificial intelligence", "machine learning", "deep learning",
    "data science", "data mining", "big data", "cybersecurity", "cyber security",
    "computer network", "telecommunication", "robotic", "computer vision",
    "natural language processing", "cloud computing", "high performance computing",
    "distributed computing", "internet of things", "human computer interaction",
)
FILTER_VERSION = "euroscivoc-it-v1"


def normalize(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).casefold()).strip()


def it_project_ids(vocabulary: pd.DataFrame) -> set[str]:
    from eu_impact.ids import normalize_grant_id

    # Include descendants of matched taxonomy paths, as well as titles.
    text = (vocabulary["euroSciVocPath"].fillna("") + " " +
            vocabulary["euroSciVocTitle"].fillna("")).map(normalize)
    pattern = r"\b(?:" + "|".join(re.escape(term) for term in IT_TERMS) + r")\w*\b"
    matched = vocabulary.loc[text.str.contains(pattern, regex=True), "projectID"]
    return {value for value in matched.map(normalize_grant_id) if value}


def partition(ids: list[str], person: int) -> list[str]:
    if person not in range(1, WORKERS + 1):
        raise ValueError(f"person must be between 1 and {WORKERS}")
    return sorted(set(ids))[person - 1::WORKERS]


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sha256_zip_member(path: Path, member: str) -> str:
    """Hash the input CSV bytes, ignoring ZIP packaging differences."""
    with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
