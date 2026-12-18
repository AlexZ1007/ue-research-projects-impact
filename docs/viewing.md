# Viewing the tables

The Parquet files in `data/processed/` currently hold the 30-project validation sample. These commands print them in the terminal. `uv sync` installs the `duckdb` command used here. `objective` is long, so the projects query lists columns instead of `SELECT *`.

```bash
uv run duckdb -c "SELECT project_id, acronym, title, field, ec_contribution, total_cost, start_date, end_date, coordinator_country FROM 'data/processed/projects.parquet' LIMIT 30"
```

```bash
uv run duckdb -c "SELECT * FROM 'data/processed/organisations.parquet' LIMIT 30"
```

```bash
uv run duckdb -c "SELECT project_id, doi, output_type, publication_date, timing, cited_by_count, citations_in_window, citations_excl_self, fwci, citation_percentile, is_oa, is_review, zenodo_views, zenodo_downloads, sources FROM 'data/processed/outputs.parquet' LIMIT 30"
```

```bash
uv run duckdb -c "SELECT * FROM 'data/processed/project_metrics.parquet' LIMIT 30"
```

The coverage note for this sample is `data/processed/coverage.md`.

## Preview tables

`data/runs/worker-3/preview/` holds the tables for one of the three cohort workers: 1,817 projects, with a coverage note in `coverage.md`. Self-citation counts are empty in these tables.

`data/runs/merged-preview/` combines workers 2 and 3: 3,634 of the 5,452 projects, without worker 1. `overview.csv` has one row per project. Zenodo was pulled for only the first 1,000 projects of worker 2. To rebuild it:

```bash
uv run python -m eu_impact.build.preview_merge
```

## Comparison page

This writes `docs/comparison.html`, two searchable tables that rank projects by any two metrics, starting with CORDIS publications and citations per million euro (reviews left out). It reads the tables in `data/runs/merged-preview/`; `--source` names another folder. CORDIS publications are the output rows that CORDIS reported. When the tables have no self-citation counts, self-citations are included. Open the file in a browser.

```bash
uv run python -m eu_impact.build.compare_page
```
