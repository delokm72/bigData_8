# Shared helpers for the pipeline scripts: paths, series config, API access,
# record normalization, data quality checks, CSV/metadata/log persistence.
# Imported by backfill.py and refresh.py; not meant to be run directly.
import csv
import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "series.json"
NORMALIZED_DIR = ROOT_DIR / "data" / "normalized"
LOG_PATH = ROOT_DIR / "logs" / "pipeline_runs.jsonl"
METADATA_DIR = ROOT_DIR / "metadata"

REQUIRED_SERIES_KEYS = ("name", "endpoint_path", "date_field", "value_field", "start_date")
CSV_COLUMNS = ["series_name", "date", "value", "loaded_at"]
REQUEST_TIMEOUT_SECONDS = 30


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ensure_directories() -> None:
    for directory in (NORMALIZED_DIR, LOG_PATH.parent, METADATA_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def load_series_config(path: Path = CONFIG_PATH) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as file:
        config = json.load(file)

    series_list = config.get("series")
    if not isinstance(series_list, list) or not series_list:
        raise ValueError(f"{path} must contain a non-empty 'series' list")

    names = set()
    for series in series_list:
        missing = [key for key in REQUIRED_SERIES_KEYS if not series.get(key)]
        if missing:
            raise ValueError(f"Series {series.get('name', '?')!r} is missing keys: {missing}")
        if series["name"] in names:
            raise ValueError(f"Duplicate series name: {series['name']}")
        names.add(series["name"])
        date.fromisoformat(series["start_date"])
    return series_list


def metadata_path(series_name: str) -> Path:
    return METADATA_DIR / f"{series_name}.json"


def normalized_path(series_name: str) -> Path:
    return NORMALIZED_DIR / f"{series_name}.csv"


def read_metadata(series_name: str) -> dict[str, Any]:
    path = metadata_path(series_name)
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def write_metadata(series_name: str, metadata: dict[str, Any]) -> None:
    with metadata_path(series_name).open("w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)
        file.write("\n")


def append_log(entry: dict[str, Any]) -> None:
    with LOG_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def fetch_api_records(endpoint_path: str, params: dict[str, str]) -> list[dict[str, Any]]:
    base_url = os.environ.get("DATA_API_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError("DATA_API_BASE_URL is not set")

    url = f"{base_url.rstrip('/')}/{endpoint_path.lstrip('/')}"
    if params:
        url += "?" + urllib.parse.urlencode(params)

    headers = {"Accept": "application/json"}
    token = os.environ.get("DATA_API_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"API returned HTTP {error.code} for {endpoint_path}") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"API request failed for {endpoint_path}: {error}") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"API returned invalid JSON for {endpoint_path}") from error

    if isinstance(payload, dict):
        payload = payload.get("records", payload.get("data"))
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected API response shape for {endpoint_path}")
    return payload


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def normalize_records(series: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    loaded_at = utc_now_iso()
    normalized = []
    for record in records:
        raw_date = record.get(series["date_field"])
        raw_value = record.get(series["value_field"])

        # Invalid values are kept as-is so quality_check can report them.
        observation_date = None if _is_empty(raw_date) else str(raw_date).strip()[:10]
        if _is_empty(raw_value):
            value = None
        else:
            try:
                value = float(raw_value) if not isinstance(raw_value, bool) else raw_value
            except (TypeError, ValueError):
                value = raw_value

        normalized.append(
            {
                "series_name": series["name"],
                "date": observation_date,
                "value": value,
                "loaded_at": loaded_at,
            }
        )
    return normalized


def quality_check(series_name: str, records: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    warnings: list[str] = []
    seen_dates: set[str] = set()

    for index, record in enumerate(records):
        observation_date = record.get("date")
        value = record.get("value")

        if observation_date is None:
            warnings.append(f"row {index}: missing date")
        else:
            try:
                date.fromisoformat(observation_date)
            except ValueError:
                warnings.append(f"row {index}: invalid date {observation_date!r}")
            if observation_date in seen_dates:
                warnings.append(f"row {index}: duplicate date {observation_date}")
            seen_dates.add(observation_date)

        if value is None:
            warnings.append(f"row {index}: missing value for {observation_date}")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            warnings.append(f"row {index}: non-numeric value {value!r} for {observation_date}")

    return not warnings, warnings


def write_normalized(series_name: str, records: list[dict[str, Any]], append: bool) -> None:
    path = normalized_path(series_name)
    write_header = not append or not path.exists() or path.stat().st_size == 0
    with path.open("a" if append else "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerows(records)


def latest_observation_date(records: list[dict[str, Any]]) -> str | None:
    dates = [record["date"] for record in records if record.get("date")]
    return max(dates) if dates else None


def filter_new_records(records: list[dict[str, Any]], last_observation_date: str | None) -> list[dict[str, Any]]:
    if not last_observation_date:
        return list(records)
    # Rows without a date are kept so quality_check can flag them.
    return [r for r in records if not r.get("date") or r["date"] > last_observation_date]
