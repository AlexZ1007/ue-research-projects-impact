"""Write a page with two tables that rank the projects by any two metrics.

The page starts with the publications CORDIS lists on the left and citations in
the window per million euro of EU contribution, reviews left out, on the right.
Self-citations are left out when the tables have that count, and are included
otherwise. The ranks are computed in the page.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

from eu_impact.config import ROOT
from eu_impact.distributed import cordis_baseline

log = logging.getLogger(__name__)

SOURCE = ROOT / "data" / "runs" / "merged-preview"
OUTPUT = ROOT / "docs" / "comparison.html"
TEMPLATE = Path(__file__).with_name("compare_page.html")
# The first two are the tables shown when the page opens.
METRICS = [
    ("publications", "CORDIS publications"),
    ("per_million", "Citations per €1M (no reviews)"),
    ("n_outputs", "All outputs"),
    ("citations_in_window", "Citations in 3-year window"),
    ("citations_excl_self", "Citations without self-citations"),
    ("n_outputs_per_million_eur", "Outputs per €1M"),
    ("mean_fwci", "Mean field-weighted citation impact"),
    ("pct_top10", "Share in top 10%"),
    ("pct_oa", "Open access share"),
    ("n_organisations", "Organisations"),
    ("n_countries", "Countries"),
    ("zenodo_downloads", "Zenodo downloads"),
    ("ec_contribution", "EU contribution (€)"),
]


def table_data(
    projects: pd.DataFrame, metrics: pd.DataFrame, outputs: pd.DataFrame, publications: pd.DataFrame
) -> dict:
    """Return the metrics that have values, and each project's value for them."""
    self_excluded = bool(outputs["citations_excl_self"].notna().any())
    column = "citations_excl_self" if self_excluded else "citations_in_window"
    cited = outputs[~outputs["is_review"].astype(bool)].groupby("project_id")[column].sum(min_count=1)
    listed = publications["project_id"].astype(str).value_counts()

    frame = projects[["project_id", "acronym", "ec_contribution"]].merge(metrics, on="project_id", how="left")
    ids = frame["project_id"].astype(str)
    frame["publications"] = ids.map(listed).fillna(0).astype(int)
    contribution = frame["ec_contribution"].where(frame["ec_contribution"] > 0)
    frame["per_million"] = (ids.map(cited).astype(float) / contribution * 1e6).round()

    shown = [(key, label) for key, label in METRICS if key in frame and frame[key].notna().any()]
    rows = [
        {
            "name": str(record["acronym"]),
            "values": [None if pd.isna(record[key]) else round(float(record[key]), 4) for key, _ in shown],
        }
        for record in frame.to_dict("records")
    ]
    return {"metrics": shown, "rows": rows, "selfExcluded": self_excluded}


def render(data: dict, template: str) -> str:
    # "<" is escaped so no acronym can close the script element.
    return template.replace("__DATA__", json.dumps(data, allow_nan=False).replace("<", "\\u003c"))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Write the ranking comparison page.")
    parser.add_argument("--source", type=Path, default=SOURCE, help="folder with the preview tables")
    source = parser.parse_args().source.resolve()
    if not (source / "projects.parquet").exists():
        raise SystemExit(f"No projects.parquet in {source}.")
    outputs = pd.read_parquet(source / "outputs.parquet")
    data = table_data(
        pd.read_parquet(source / "projects.parquet"),
        pd.read_parquet(source / "project_metrics.parquet"),
        outputs,
        cordis_baseline(outputs),
    )
    OUTPUT.write_text(render(data, TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
    log.info("wrote %s (%s projects from %s)", OUTPUT, len(data["rows"]), source)


if __name__ == "__main__":
    main()
