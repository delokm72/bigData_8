from common import ensure_directories, load_series_config


def refresh_series(series: dict) -> None:
    # TODO:
    # 1. Read metadata from the previous successful run.
    # 2. Fetch and normalize records newer than the last observation.
    # 3. Append only records that pass quality checks.
    # 4. Record appended, skipped, or failed as the outcome.
    # 5. Update metadata and append a structured monitoring log entry.
    raise NotImplementedError


def main() -> None:
    ensure_directories()
    for series in load_series_config():
        refresh_series(series)


if __name__ == "__main__":
    main()
