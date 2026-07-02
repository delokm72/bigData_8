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


def refresh_series(series: dict) -> None:
    series_name = series["name"]
    run_started_at = utc_now_iso()
    metadata = read_metadata(series_name)
    last_observation_date = metadata.get("last_observation_date")
    params = {"since": last_observation_date} if last_observation_date else {"start_date": series.get("start_date", "")}

    raw_records = fetch_api_records(series["endpoint_path"], params)
    normalized_records = normalize_records(series, raw_records)
    new_records = filter_new_records(normalized_records, last_observation_date)

    if not new_records:
        outcome = "skipped"
        warnings = ["No new data found"]
        success = True
        new_last_observation_date = last_observation_date
        records_added = 0
    else:
        passed_quality_check, warnings = quality_check(series_name, new_records)
        success = passed_quality_check
        records_added = len(new_records) if passed_quality_check else 0
        outcome = "appended" if passed_quality_check else "failed"
        new_last_observation_date = latest_observation_date(new_records) if passed_quality_check else last_observation_date

        if passed_quality_check:
            write_normalized(series_name, new_records, append=True)

    updated_metadata = {
        **metadata,
        "series_name": series_name,
        "last_run_at": utc_now_iso(),
        "last_successful_run_at": utc_now_iso() if success else metadata.get("last_successful_run_at"),
        "last_observation_date": new_last_observation_date,
        "records_added_last_run": records_added,
        "success": success,
        "last_outcome": outcome,
        "warnings": warnings,
    }
    write_metadata(series_name, updated_metadata)

    append_log(
        {
            "timestamp": utc_now_iso(),
            "run_started_at": run_started_at,
            "series_name": series_name,
            "new_records_added": records_added,
            "success": success,
            "outcome": outcome,
            "warnings": warnings,
        }
    )


def main() -> None:
    ensure_directories()
    for series in load_series_config():
        refresh_series(series)


if __name__ == "__main__":
    main()
