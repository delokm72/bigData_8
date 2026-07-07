from common import (
    append_log,
    ensure_directories,
    fetch_api_records,
    latest_observation_date,
    load_series_config,
    normalize_records,
    quality_check,
    utc_now_iso,
    write_metadata,
    write_normalized,
)


def backfill_series(series: dict) -> None:
    series_name = series["name"]
    run_started_at = utc_now_iso()
    params = {"start_date": series.get("start_date", "")}

    raw_records = fetch_api_records(series["endpoint_path"], params)
    normalized_records = normalize_records(series, raw_records)
    passed_quality_check, warnings = quality_check(series_name, normalized_records)

    if passed_quality_check:
        write_normalized(series_name, normalized_records, append=False)

    metadata = {
        "series_name": series_name,
        "last_run_at": utc_now_iso(),
        "last_successful_run_at": utc_now_iso() if passed_quality_check else None,
        "last_observation_date": latest_observation_date(normalized_records) if passed_quality_check else None,
        "records_written": len(normalized_records) if passed_quality_check else 0,
        "success": passed_quality_check,
        "warnings": warnings,
    }
    write_metadata(series_name, metadata)

    append_log(
        {
            "timestamp": utc_now_iso(),
            "run_started_at": run_started_at,
            "series_name": series_name,
            "new_records_added": len(normalized_records) if passed_quality_check else 0,
            "success": passed_quality_check,
            "outcome": "backfilled" if passed_quality_check else "failed",
            "warnings": warnings,
        }
    )


def main() -> None:
    ensure_directories()
    for series in load_series_config():
        backfill_series(series)


if __name__ == "__main__":
    main()
