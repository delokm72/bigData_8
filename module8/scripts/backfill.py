from common import ensure_directories, load_series_config


def backfill_series(series: dict) -> None:
    # TODO:
    # 1. Fetch historical records for the configured series.
    # 2. Normalize and quality-check the records.
    # 3. Write normalized data only when validation succeeds.
    # 4. Persist metadata with a visible success flag.
    # 5. Append one structured monitoring log entry.
    raise NotImplementedError


def main() -> None:
    ensure_directories()
    for series in load_series_config():
        backfill_series(series)


if __name__ == "__main__":
    main()
