"""Combine the worker tables available so far into one preview.

Unlike ``eu_impact.distributed merge``, this needs no manifests and accepts a
partial cohort, so its result is a preview and not the final dataset.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from eu_impact.build.coverage import render
from eu_impact.distributed import RUNS, TABLES, cordis_baseline

log = logging.getLogger(__name__)

SOURCES = [RUNS / "worker-2" / "processed", RUNS / "worker-3" / "preview"]
DESTINATION = RUNS / "merged-preview"


def combine(folders: list[Path]) -> dict[str, pd.DataFrame]:
    """Stack each table across folders, refusing projects that appear twice."""
    merged = {}
    for name in TABLES:
        parts = [pd.read_parquet(folder / f"{name}.parquet") for folder in folders]
        if any(set(part.columns) != set(parts[0].columns) for part in parts):
            raise ValueError(f"Column mismatch in {name}")
        seen: set[str] = set()
        for folder, part in zip(folders, parts, strict=True):
            ids = set(part["project_id"].astype(str))
            if ids & seen:
                raise ValueError(f"{folder} repeats projects in {name}")
            seen |= ids
        merged[name] = pd.concat(parts, ignore_index=True).sort_values("project_id", kind="stable")
    return merged


def overview(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per project: its description and its metrics."""
    projects = tables["projects"].drop(columns=["objective", "results_summary", "retrieved_at"])
    return projects.merge(tables["project_metrics"], on="project_id", how="left", validate="one_to_one")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="*", default=SOURCES)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    tables = combine(args.folders)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_parquet(args.output / f"{name}.parquet", index=False)
    overview(tables).to_csv(args.output / "overview.csv", index=False)
    outputs = tables["outputs"]
    text = render(tables["projects"], outputs, cordis_baseline(outputs))
    (args.output / "coverage.md").write_text(
        text.replace("# Pilot coverage", "# IT cohort preview coverage (partial)", 1), encoding="utf-8"
    )
    log.info("wrote %s (%s projects)", args.output, len(tables["projects"]))


if __name__ == "__main__":
    main()
