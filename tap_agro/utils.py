"""Utilities for tap-agro."""

from __future__ import annotations

import csv
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def today_minus_days_iso(days: int = 2) -> str:
    """Return UTC date minus `days` in YYYY-MM-DD format."""
    return (date.today() - timedelta(days=days)).isoformat()


def parse_yyyymmdd(raw_date: str) -> str:
    """Convert YYYYMMDD to YYYY-MM-DD."""
    return f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"


def normalize_nasa_value(value: Any) -> Any:
    """Convert NASA missing value sentinel to None."""
    return None if value == -999 else value


def _normalize_location(item: dict[str, Any], source_catalog: str, source_type: str) -> dict[str, Any]:
    """Normalize a location object into the required canonical shape."""
    return {
        "location_id": str(item["location_id"]),
        "location_name": item["location_name"],
        "province_name": item.get("province_name"),
        "department_name": item.get("department_name"),
        "municipality_name": item.get("municipality_name"),
        "latitude": float(item["latitude"]),
        "longitude": float(item["longitude"]),
        "elevation": float(item["elevation"]) if item.get("elevation") not in (None, "") else None,
        "country_code": item.get("country_code", "AR"),
        "source_catalog": source_catalog,
        "x_source_type": source_type,
        "is_active": bool(item.get("is_active", True)),
    }


def _read_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle)]


def _read_json(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("locations"), list):
        return data["locations"]
    raise ValueError("JSON catalog must be a list or object with a 'locations' list.")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def load_locations_from_catalog(location_catalog_path: str) -> list[dict[str, Any]]:
    """Load and normalize locations from CSV, JSON, or JSONL file."""
    path = Path(location_catalog_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        source_rows = _read_csv(path)
    elif suffix == ".json":
        source_rows = _read_json(path)
    elif suffix == ".jsonl":
        source_rows = _read_jsonl(path)
    else:
        raise ValueError("Unsupported location catalog format. Use CSV, JSON, or JSONL.")

    source_catalog = str(path)
    return [_normalize_location(item=row, source_catalog=source_catalog, source_type="file") for row in source_rows]
