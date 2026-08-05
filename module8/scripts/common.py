import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "series.json"
NORMALIZED_DIR = ROOT_DIR / "data" / "normalized"
LOG_PATH = ROOT_DIR / "logs" / "pipeline_runs.jsonl"
METADATA_DIR = ROOT_DIR / "metadata"


def utc_now_iso() -> str:
    # TODO: Return the current UTC timestamp in ISO 8601 format.
    raise NotImplementedError


def ensure_directories() -> None:
    # TODO: Create the normalized data, log, and metadata directories.
    raise NotImplementedError


def load_series_config(path: Path = CONFIG_PATH) -> list[dict[str, Any]]:
    # TODO: Load and validate the series list from series.json.
    raise NotImplementedError


def metadata_path(series_name: str) -> Path:
    # TODO: Return the metadata path for a series.
    raise NotImplementedError


def normalized_path(series_name: str) -> Path:
    # TODO: Return the normalized CSV path for a series.
    raise NotImplementedError


def read_metadata(series_name: str) -> dict[str, Any]:
    # TODO: Read existing metadata or return an empty mapping.
    raise NotImplementedError


def write_metadata(series_name: str, metadata: dict[str, Any]) -> None:
    # TODO: Persist metadata as formatted JSON.
    raise NotImplementedError


def append_log(entry: dict[str, Any]) -> None:
    # TODO: Append one structured JSON line to the monitoring log.
    raise NotImplementedError


def fetch_api_records(endpoint_path: str, params: dict[str, str]) -> list[dict[str, Any]]:
    # TODO: Build an authenticated API request and return its records.
    raise NotImplementedError


def normalize_records(series: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # TODO: Normalize API records to series_name, date, value, and loaded_at.
    raise NotImplementedError


def quality_check(series_name: str, records: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    # TODO: Validate required, numeric, and unique observation values.
    raise NotImplementedError


def write_normalized(series_name: str, records: list[dict[str, Any]], append: bool) -> None:
    # TODO: Write or append normalized records as CSV.
    raise NotImplementedError


def latest_observation_date(records: list[dict[str, Any]]) -> str | None:
    # TODO: Return the latest non-empty observation date.
    raise NotImplementedError


def filter_new_records(records: list[dict[str, Any]], last_observation_date: str | None) -> list[dict[str, Any]]:
    # TODO: Keep only records newer than the last successful observation.
    raise NotImplementedError
