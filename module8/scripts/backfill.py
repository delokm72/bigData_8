# Initial historical load: for every series in series.json, fetch all records
# since its start_date, run quality checks, and (only if they pass) overwrite
# the normalized CSV, write metadata with a success flag, and log the run.
# Run once before the scheduled refreshes, or manually via workflow_dispatch.
import sys

from common import (
    append_log,
    ensure_directories,
    fetch_api_records,
    latest_observation_date,
    load_series_config,
    normalize_records,
    quality_check,
    read_metadata,
    utc_now_iso,
    write_metadata,
    write_normalized,
)


def backfill_series(series: dict) -> bool:
    name = series["name"]
    run_at = utc_now_iso()
    previous = read_metadata(name)
    warnings: list[str] = []
    new_records = 0
    outcome = "failed"
    success = False
    error = None

    try:
        raw = fetch_api_records(series["endpoint_path"], {"start_date": series["start_date"]})
        records = normalize_records(series, raw)
        if not records:
            warnings.append("API returned no records")
        else:
            passed, warnings = quality_check(name, records)
            if passed:
                write_normalized(name, records, append=False)
                new_records = len(records)
                outcome, success = "appended", True
    except Exception as exc:  # noqa: BLE001 - any failure must be logged, not crash the other series
        error = str(exc)
        warnings.append(error)

    metadata = {
        "series_name": name,
        "mode": "backfill",
        "last_run_at": run_at,
        "last_outcome": outcome,
        "success": success,
        "last_success_at": run_at if success else previous.get("last_success_at"),
        "last_observation_date": latest_observation_date(records) if success else previous.get("last_observation_date"),
        "row_count": new_records if success else previous.get("row_count", 0),
        "warnings": warnings,
    }
    if error:
        metadata["last_error"] = error
    write_metadata(name, metadata)

    append_log(
        {
            "timestamp": run_at,
            "series": name,
            "mode": "backfill",
            "new_records": new_records,
            "success": success,
            "warnings": warnings,
            "outcome": outcome,
        }
    )
    print(f"[backfill] {name}: outcome={outcome} success={success} new_records={new_records} warnings={warnings}")
    return success


def main() -> None:
    ensure_directories()
    results = [backfill_series(series) for series in load_series_config()]
    if not all(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
