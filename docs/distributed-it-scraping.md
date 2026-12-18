# IT Cohort — Distributed Scraping

The dataset contains only IT projects. This run builds the full IT subset of the existing Horizon 2020 scope (CLOSED projects ending 2018–2022, three-year citation window). The normal 30-project pilot remains unchanged without distributed mode.

## Set up on every computer

Check out the same commit, use Python 3.11+ and uv, then run:

```bash
uv sync
cp .env.example .env
```

On Windows PowerShell use `Copy-Item .env.example .env` instead. Do not overwrite an existing .env; edit it:

```dotenv
OPENALEX_MAILTO=your-email@example.com
OPENALEX_API_KEY=your-own-key
```

Each person should use their own authorized OpenAlex key and check their quota. Do not share or commit keys. No database or other API keys are needed by the current code.

## Independent downloads — no shared raw data

All three workers can start at the same time. Each downloads the CORDIS bulk ZIPs independently from the configured URLs into its own local `data/runs/worker-N/raw/cordis/` and fetches API data for its own grant IDs. No worker waits for another worker and no raw data is exchanged. The distributed cache is separate from the pilot cache and is reused on retry.

Use the same code revision and `config/pilot.yaml` on all computers. Start during the same source release; the merge compares SHA-256 hashes of the CSV contents (not ZIP packaging) and configuration to reject mismatched snapshots. If a source actually changes during the run, do not mix the results: rerun the affected worker(s) against a common release. The optional `--prepare-only` command just counts the cohort locally; it is not required.

The filter matches IT-related EuroSciVoc paths or titles (including computer science, information technology, software, AI, security, networks, data science and robotics). This is a transparent heuristic, not a validated exhaustive taxonomy. The sorted grant IDs are assigned round-robin: the 5,452 grants of the December 2026 run split into 1,818, 1,817 and 1,817.

## Run overnight

Person 1:
```bash
uv run python -m eu_impact.distributed run --person 1
```
Person 2:
```bash
uv run python -m eu_impact.distributed run --person 2
```
Person 3:
```bash
uv run python -m eu_impact.distributed run --person 3
```

Keep each process running and the computer awake. Run one worker per computer. Each runs CORDIS, OpenAIRE, Zenodo, OpenAlex, self-citation exclusion, table building and coverage. If a request fails, rerun the same command after resolving the error; the existing raw cache is reused. Do not use multiple keys to evade provider limits. The per-request delay and quotas can make completion overnight impossible, especially self-citation exclusion; monitor logs and provider budget. Existing source pagination caps and missing source metadata still apply.

## Merge completed results

Each worker sends their entire `data/runs/worker-N/processed/` folder (only four final Parquet tables, coverage note and manifest). The manifest is emitted only after all steps finish. Put the folders on one machine as, for example, `incoming/worker-1`, `incoming/worker-2` and `incoming/worker-3`.

```bash
uv run python -m eu_impact.distributed merge incoming/worker-1 incoming/worker-2 incoming/worker-3
```

The merge rejects missing/duplicate workers, mismatched snapshots/configuration, incorrect grant partitions, incomplete project or metric tables, foreign project IDs and file checksum failures. It combines the four tables by rows, preserving project IDs and per-project metrics. Final coverage is reconstructed from the merged output source provenance; no raw or interim files are needed. The final dataset is in `data/runs/merged/` (four Parquet files, final coverage note and manifest). To rerun choose a new destination with `--output`.

The dataset is not a list of currently open funding calls; it is the historical funded research cohort. Source coverage gaps, including the missing CORDIS results summary, are unchanged.
