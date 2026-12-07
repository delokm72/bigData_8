# Scheduled incremental update: for every series, fetch records newer than the
# last observation stored in metadata and append only new ones that pass quality
# checks. Outcome is appended, skipped (no new data / failed quality check) or
# failed (API error); metadata and a monitoring log entry are written every time.
import sys

from common import (
    append_log,
    ensure_directories,
    fetch_api_records,
    filter_new_records,
    latest_observation_date,
    load_series_config,
    normalize_records,
    quality_check,
    read_metadata,
    utc_now_iso,
    write_metadata,
    write_normalized,
)


def refresh_series(series: dict) -> bool:
    """Returns False only when the run failed (not when it was skipped)."""
    name = series["name"]
    run_at = utc_now_iso()
    previous = read_metadata(name)
    last_observation = previous.get("last_observation_date")

    warnings: list[str] = []
    new_records = 0
    outcome = "failed"
    success = False
    error = None
    new_last_observation = last_observation
    row_count = previous.get("row_count", 0)

    try:
        if not last_observation:
            raise RuntimeError("No previous observation in metadata; run backfill first")

        raw = fetch_api_records(series["endpoint_path"], {"since": last_observation})
        fresh = filter_new_records(normalize_records(series, raw), last_observation)

        if not fresh:
            outcome, success = "skipped", True
            warnings.append("no new data")
        else:
            passed, warnings = quality_check(name, fresh)
            if passed:
                write_normalized(name, fresh, append=True)
                new_records = len(fresh)
                new_last_observation = latest_observation_date(fresh)
                row_count += new_records
                outcome, success = "appended", True
            else:
                outcome = "skipped"
                warnings.append("quality check failed; append skipped")
    except Exception as exc:  # noqa: BLE001 - any failure must be logged, not crash the other series
        error = str(exc)
        warnings.append(error)

    metadata = {
        **previous,
        "series_name": name,
        "mode": "refresh",
        "last_run_at": run_at,
        "last_outcome": outcome,
        "success": success,
        "last_success_at": run_at if success else previous.get("last_success_at"),
        "last_observation_date": new_last_observation,
        "row_count": row_count,
        "warnings": warnings,
    }
    metadata.pop("last_error", None)
    if error:
        metadata["last_error"] = error
    write_metadata(name, metadata)

    append_log(
        {
            "timestamp": run_at,
            "series": name,
            "mode": "refresh",
            "new_records": new_records,
            "success": success,
            "warnings": warnings,
            "outcome": outcome,
        }
    )
    print(f"[refresh] {name}: outcome={outcome} success={success} new_records={new_records} warnings={warnings}")
    return outcome != "failed"


def main() -> None:
    ensure_directories()
    results = [refresh_series(series) for series in load_series_config()]
    if not all(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
