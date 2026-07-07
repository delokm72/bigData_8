import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "series.json"
NORMALIZED_DIR = ROOT_DIR / "data" / "normalized"
LOG_PATH = ROOT_DIR / "logs" / "pipeline_runs.jsonl"
METADATA_DIR = ROOT_DIR / "metadata"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ensure_directories() -> None:
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)


def load_series_config(path: Path = CONFIG_PATH) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    series = config.get("series", [])
    if not isinstance(series, list) or not series:
        raise ValueError("series.json must define a non-empty 'series' list")

    return series


def metadata_path(series_name: str) -> Path:
    return METADATA_DIR / f"{series_name}.json"


def normalized_path(series_name: str) -> Path:
    return NORMALIZED_DIR / f"{series_name}.csv"


def read_metadata(series_name: str) -> dict[str, Any]:
    path = metadata_path(series_name)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_metadata(series_name: str, metadata: dict[str, Any]) -> None:
    path = metadata_path(series_name)
    with path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, sort_keys=True)
        file.write("\n")


def append_log(entry: dict[str, Any]) -> None:
    with LOG_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, sort_keys=True) + "\n")


def build_url(endpoint_path: str, params: dict[str, str]) -> str:
    base_url = os.environ.get("DATA_API_BASE_URL")
    if not base_url:
        raise RuntimeError("DATA_API_BASE_URL must be provided by environment variable or GitHub Secret")

    url = base_url.rstrip("/") + "/" + endpoint_path.lstrip("/")
    if params:
        url = f"{url}?{urlencode(params)}"
    return url


def fetch_api_records(endpoint_path: str, params: dict[str, str]) -> list[dict[str, Any]]:
    url = build_url(endpoint_path, params)
    token = os.environ.get("DATA_API_TOKEN")
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(f"API returned HTTP {error.code} for {url}") from error
    except URLError as error:
        raise RuntimeError(f"API request failed for {url}: {error.reason}") from error

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        return payload["records"]
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return payload["data"]

    raise ValueError("API response must be a list or contain a list field named 'records' or 'data'")


def normalize_records(series: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    date_field = series["date_field"]
    value_field = series["value_field"]
    series_name = series["name"]

    normalized = []
    for record in records:
        normalized.append(
            {
                "series_name": series_name,
                "date": str(record.get(date_field, "")).strip(),
                "value": record.get(value_field),
                "loaded_at": utc_now_iso(),
            }
        )
    return normalized


def quality_check(series_name: str, records: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    warnings = []
    if not records:
        warnings.append("No records returned")
        return False, warnings

    seen_dates = set()
    for record in records:
        date_value = record.get("date")
        metric_value = record.get("value")

        if not date_value:
            warnings.append("Record with missing date")
        if metric_value in (None, ""):
            warnings.append(f"Record with missing value for date {date_value}")

        try:
            float(metric_value)
        except (TypeError, ValueError):
            warnings.append(f"Record with non-numeric value for date {date_value}")

        if date_value in seen_dates:
            warnings.append(f"Duplicate date {date_value}")
        seen_dates.add(date_value)

    return len(warnings) == 0, warnings


def write_normalized(series_name: str, records: list[dict[str, Any]], append: bool) -> None:
    path = normalized_path(series_name)
    file_exists = path.exists()
    mode = "a" if append else "w"

    with path.open(mode, encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["series_name", "date", "value", "loaded_at"])
        if not append or not file_exists:
            writer.writeheader()
        writer.writerows(records)


def latest_observation_date(records: list[dict[str, Any]]) -> str | None:
    dates = sorted(record["date"] for record in records if record.get("date"))
    return dates[-1] if dates else None


def filter_new_records(records: list[dict[str, Any]], last_observation_date: str | None) -> list[dict[str, Any]]:
    if not last_observation_date:
        return records
    return [record for record in records if record.get("date", "") > last_observation_date]
