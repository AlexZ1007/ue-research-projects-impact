"""Run and combine three independent IT cohort workers."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from eu_impact.cohort import FILTER_VERSION, WORKERS, partition, sha256_file

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "data" / "runs"
TABLES = ("projects", "organisations", "outputs", "project_metrics")
FILES = tuple(f"{name}.parquet" for name in TABLES)
STEPS = ("pull.cordis", "pull.openaire", "pull.zenodo", "pull.openalex",
         "pull.citations", "build.tables", "build.coverage")


def run(person: int, prepare_only: bool = False) -> None:
    base = RUNS / f"worker-{person}"
    processed = base / "processed"
    marker = processed / "manifest.json"
    marker.unlink(missing_ok=True)
    env = dict(os.environ, EU_IMPACT_PERSON=str(person))
    for step in (STEPS[:1] if prepare_only else STEPS):
        subprocess.run([sys.executable, "-m", f"eu_impact.{step}"],
                       cwd=ROOT, env=env, check=True)
    if prepare_only:
        print(f"Cohort manifest: {base / 'interim' / 'cohort_manifest.json'}")
        return
    manifest = json.loads((base / "interim" / "cohort_manifest.json").read_text())
    manifest["files"] = {name: sha256_file(processed / name) for name in FILES}
    marker.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Finished. Share the entire folder: {processed}")


def validate_manifests(manifests: list[dict]) -> dict[int, dict]:
    by_person = {m["person"]: m for m in manifests}
    if len(manifests) != WORKERS or set(by_person) != set(range(1, WORKERS + 1)):
        raise ValueError("Exactly one completed manifest for each worker (1, 2, 3) is required.")
    reference = by_person[1]
    ids = reference["cohort_ids"]
    if ids != sorted(set(ids)) or not ids:
        raise ValueError("Invalid cohort ID list.")
    for person, m in by_person.items():
        if (m["workers"] != WORKERS or m["filter_version"] != FILTER_VERSION
                or m["snapshot"] != reference["snapshot"] or m["cohort_ids"] != ids):
            raise ValueError("Workers used different CORDIS snapshots, configurations or cohorts.")
        if m["assigned_ids"] != partition(ids, person):
            raise ValueError(f"Worker {person} assigned IDs do not match its partition.")
    return by_person


def cordis_baseline(outputs):
    """Recover CORDIS DOI pairs from the merged source provenance."""
    mask = outputs["sources"].fillna("").map(lambda value: "cordis" in value.split("|"))
    return outputs.loc[mask, ["project_id", "doi"]]


def merge(folders: list[Path], destination: Path) -> None:
    import pandas as pd
    from eu_impact.build.coverage import render

    manifests = [json.loads((folder / "manifest.json").read_text()) for folder in folders]
    by_person = validate_manifests(manifests)
    frames = {name: [] for name in FILES}
    for folder, m in zip(folders, manifests, strict=True):
        expected = set(m["assigned_ids"])
        for name in FILES:
            path = folder / name
            if sha256_file(path) != m["files"][name]:
                raise ValueError(f"Worker {m['person']} checksum mismatch: {name}")
            frame = pd.read_parquet(path)
            if frame["project_id"].isna().any():
                raise ValueError(f"Missing project ID in {path}")
            actual = set(frame["project_id"].astype(str))
            if not actual <= expected:
                raise ValueError(f"Unexpected project in {path}")
            if name in ("projects.parquet", "project_metrics.parquet"):
                if actual != expected or frame["project_id"].duplicated().any():
                    raise ValueError(f"Incomplete or duplicated projects in {path}")
            if frames[name] and set(frame.columns) != set(frames[name][0].columns):
                raise ValueError(f"Column mismatch in {path}")
            frames[name].append(frame)
    merged = {name: pd.concat(parts, ignore_index=True).sort_values("project_id", kind="stable")
              for name, parts in frames.items()}
    if destination.exists():
        raise ValueError(f"Destination already exists: {destination}. Choose a new --output.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staging = Path(tmp) / "dataset"
        staging.mkdir()
        for name in TABLES:
            merged[f"{name}.parquet"].to_parquet(staging / f"{name}.parquet", index=False)
        (staging / "coverage.md").write_text(
            render(merged["projects.parquet"], merged["outputs.parquet"],
                   cordis_baseline(merged["outputs.parquet"]))
            .replace("# Pilot coverage", "# IT cohort coverage", 1), encoding="utf-8")
        (staging / "manifest.json").write_text(json.dumps({
            "filter_version": FILTER_VERSION, "snapshot": by_person[1]["snapshot"],
            "cohort_ids": by_person[1]["cohort_ids"],
            "rows": {name: len(merged[f"{name}.parquet"]) for name in TABLES},
        }, indent=2), encoding="utf-8")
        staging.rename(destination)
    print(f"Merged {len(by_person[1]['cohort_ids'])} projects to {destination}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--person", required=True, type=int, choices=range(1, WORKERS + 1))
    worker.add_argument("--prepare-only", action="store_true", help="Download CORDIS and count projects without API pulls.")
    combine = sub.add_parser("merge")
    combine.add_argument("folders", type=Path, nargs=WORKERS)
    combine.add_argument("--output", type=Path, default=RUNS / "merged")
    args = parser.parse_args()
    if args.action == "run":
        run(args.person, args.prepare_only)
    else:
        merge(args.folders, args.output)


if __name__ == "__main__":
    main()
