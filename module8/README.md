# Module 08: Automated Data Pipeline with GitHub Actions

## Scenario

In the previous modules, LuxeStyle built the major pieces of a data platform:

- Module 2 explored storage formats
- Module 3 introduced ETL and ELT
- Module 4 moved order events in real time with Kafka
- Module 5 processed batch and streaming analytics with Spark
- Module 6 chose SQL and NoSQL stores for different data needs
- Module 7 orchestrated pipeline tasks with Airflow

This final module adds automation at the repository level.

The business now wants a scheduled refresh pipeline that can run without a laptop, without manual clicks, and without hard-coded credentials.

You will build a GitHub Actions workflow that performs an initial backfill, runs scheduled incremental refreshes, writes structured monitoring logs, and commits refreshed data artifacts back to the repository.

---

## Objective

Build and deploy a fully automated data refresh pipeline using GitHub Actions, from initial backfill to scheduled incremental updates and basic monitoring.

You will:

- prepare a repository structure for an automated data pipeline
- define at least two data series in `module8/series.json`
- implement a historical backfill script
- implement an incremental refresh script
- run data quality checks before writing output
- store normalized data and metadata locally
- create a scheduled GitHub Actions workflow
- read credentials from GitHub repository secrets
- write structured logs after every run
- collect evidence for successful append and skipped refresh runs

---

## Repository Structure

This module keeps the GitHub Actions workflow at `.github/workflows/`, because GitHub Actions only runs workflows from that root location.

All learner-facing Module 8 files are inside the selectable `module8/` folder so repository tree tools that only allow folder selection can select the full assignment package.

```text
.
├── .github/
│   └── workflows/
│       └── data_refresh.yml
└── module8/
    ├── data/
    │   └── normalized/
    ├── docs/
    │   └── evidence/
    ├── logs/
    ├── metadata/
    ├── scripts/
    │   ├── backfill.py
    │   ├── common.py
    │   └── refresh.py
    ├── series.json
    ├── TODO.md
    └── module8.py
```

---

## Part 1. Prepare the Repository

Review the provided repository structure.

The final solution must include:

- separate folders for scripts, normalized data, metadata, logs, and evidence
- `module8/series.json` defining at least two data series
- `.github/workflows/data_refresh.yml`
- no credentials committed to Git

The starter `module8/series.json` uses LuxeStyle-style KPI series:

- `daily_revenue`
- `daily_orders`

You may keep these or replace them with real course/API series if your task requires a specific provider.

## API Contract

The scripts expect `DATA_API_BASE_URL` to contain only the API base URL. The per-series path comes from `module8/series.json`.

For backfill, the script calls:

```text
GET {DATA_API_BASE_URL}/{endpoint_path}?start_date=YYYY-MM-DD
```

For refresh, the script calls:

```text
GET {DATA_API_BASE_URL}/{endpoint_path}?since=YYYY-MM-DD
```

The API response may be either a JSON list or an object with a `records` or `data` list:

```json
{
  "records": [
    {
      "date": "2024-01-01",
      "revenue": 12000.50,
      "orders_count": 42
    }
  ]
}
```

Each record must contain the fields referenced by the series definition:

- `date_field`
- `value_field`

If you use a mock API for local testing, document the mock URL and commands in `module8/TODO.md`.

---

## Part 2. Historical Backfill

Complete or modify:

```text
module8/scripts/backfill.py
```

The backfill script should:

1. Read series definitions from `module8/series.json`
2. Pull historical data from an API
3. Run at least one data quality check before saving
4. Save normalized output in `module8/data/normalized/`
5. Save metadata in `module8/metadata/`
6. Write a structured log entry in `module8/logs/pipeline_runs.jsonl`
7. Include a visible success flag

Example command:

```bash
DATA_API_BASE_URL="https://example-api.company.net" \
DATA_API_TOKEN="token-value" \
python3 module8/scripts/backfill.py
```

`DATA_API_TOKEN` may be omitted only if your chosen API or mock API does not require authentication.

---

## Part 3. Incremental Refresh

Complete or modify:

```text
module8/scripts/refresh.py
```

The refresh script should:

1. Read the same series definitions from `module8/series.json`
2. Check each API series for data newer than the last successful run
3. Append only incremental records
4. Skip append if there is no new data
5. Skip append and log a warning if a quality check fails
6. Update metadata after every run, regardless of outcome
7. Write a structured monitoring log entry after every series refresh

---

## Part 4. GitHub Actions Workflow

Complete or modify:

```text
.github/workflows/data_refresh.yml
```

The workflow must:

- trigger on a cron schedule
- support manual runs with `workflow_dispatch`
- allow a manual `backfill` run before regular refresh runs
- use `actions/checkout`
- read credentials from repository secrets
- run the refresh script
- commit updated data, metadata, and logs back to the repository

Expected behavior:

- scheduled runs execute `module8/scripts/refresh.py`
- manual runs can execute either `module8/scripts/backfill.py` or `module8/scripts/refresh.py`
- committed artifacts include only generated data, metadata, and logs, never credentials

Required secrets:

```text
DATA_API_BASE_URL
DATA_API_TOKEN
```

Never hard-code credential values in Python, YAML, README files, or screenshots.

---

## Part 5. Monitoring and Evidence

The pipeline must write a structured log entry after each run containing:

- timestamp
- series name
- number of new records added
- success flag
- warnings
- outcome: appended, skipped, or failed

Collect evidence in `module8/docs/evidence/` or in `module8/TODO.md`:

- repository tree output or screenshot
- full workflow YAML
- GitHub repository secrets screenshot with secret names visible and values hidden
- normalized data table first 5 rows after backfill
- metadata table after backfill with success flag visible
- GitHub Actions log for a successful append run
- GitHub Actions log for a skipped run
- structured log content after two or more runs
- quality check code snippet and log proof

---

## Expected Submission Artifacts

```text
.github/workflows/data_refresh.yml
module8/series.json
module8/scripts/backfill.py
module8/scripts/refresh.py
module8/scripts/common.py
module8/data/normalized/
module8/metadata/
module8/logs/
module8/docs/evidence/
module8/TODO.md
```

---

## Result

A final-course project demonstrating:

- automated historical backfill
- scheduled incremental data refresh
- GitHub Actions automation
- secret-based configuration
- normalized data output
- metadata management
- structured monitoring logs
- data quality guards
- evidence that the pipeline can append new data and skip safely when no new data is available
