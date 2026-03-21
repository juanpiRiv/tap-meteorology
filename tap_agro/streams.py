"""Stream definitions for tap-agro."""

from __future__ import annotations

import time
from typing import Any, Iterable, Iterator

from singer_sdk import typing as th
from singer_sdk.pagination import BaseAPIPaginator
from singer_sdk.streams import Stream
from singer_sdk.streams.rest import RESTStream

from tap_agro.constants import DAILY_VARIABLES_NASA_POWER, DAILY_VARIABLES_OPEN_METEO
from tap_agro.utils import (
    load_locations_from_catalog,
    normalize_nasa_value,
    parse_yyyymmdd,
    resolve_date_range,
    utc_now_iso,
)


class NoPagination(BaseAPIPaginator):
    """No-op paginator for single-response APIs."""

    def has_more(self, response: Any) -> bool:
        return False

    def get_next(self, response: Any) -> str | None:
        return None


class BaseAgroStream(Stream):
    """Common behavior for tap-agro streams."""

    @property
    def locations(self) -> list[dict[str, Any]]:
        catalog_path = self.config.get("location_catalog_path")
        inline_locations = self.config.get("locations") or []

        if catalog_path:
            locations = load_locations_from_catalog(catalog_path)
        elif inline_locations:
            locations = [
                {
                    "location_id": str(item["location_id"]),
                    "location_name": item["location_name"],
                    "province_name": item.get("province_name"),
                    "department_name": item.get("department_name"),
                    "municipality_name": item.get("municipality_name"),
                    "latitude": float(item["latitude"]),
                    "longitude": float(item["longitude"]),
                    "elevation": float(item["elevation"]) if item.get("elevation") not in (None, "") else None,
                    "country_code": item.get("country_code", "AR"),
                    "source_catalog": "inline_config",
                    "x_source_type": "config",
                    "is_active": bool(item.get("is_active", True)),
                }
                for item in inline_locations
            ]
        else:
            locations = [
                {
                    "location_id": "sample_rosario",
                    "location_name": "Rosario",
                    "province_name": "Santa Fe",
                    "department_name": None,
                    "municipality_name": None,
                    "latitude": -32.9587,
                    "longitude": -60.6930,
                    "elevation": None,
                    "country_code": "AR",
                    "source_catalog": "builtin_sample",
                    "x_source_type": "config",
                    "is_active": True,
                }
            ]

        province_filter = set(self.config.get("province_filter") or [])
        location_ids_filter = {str(v) for v in (self.config.get("location_ids_filter") or [])}

        if province_filter:
            locations = [loc for loc in locations if loc.get("province_name") in province_filter]
        if location_ids_filter:
            locations = [loc for loc in locations if loc["location_id"] in location_ids_filter]

        return locations


class LocationsStream(BaseAgroStream):
    """Dimension stream for geographic locations."""

    name = "locations"
    primary_keys = ["location_id"]

    schema = th.PropertiesList(
        th.Property("location_id", th.StringType, required=True),
        th.Property("location_name", th.StringType, required=True),
        th.Property("province_name", th.StringType),
        th.Property("department_name", th.StringType),
        th.Property("municipality_name", th.StringType),
        th.Property("latitude", th.NumberType, required=True),
        th.Property("longitude", th.NumberType, required=True),
        th.Property("elevation", th.NumberType),
        th.Property("country_code", th.StringType),
        th.Property("source_catalog", th.StringType, required=True),
        th.Property("x_source_type", th.StringType, required=True),
        th.Property("is_active", th.BooleanType),
        th.Property("x_loaded_at", th.DateTimeType, required=True),
    ).to_dict()

    def get_records(self, context: dict[str, Any] | None) -> Iterable[dict[str, Any]]:
        loaded_at = utc_now_iso()
        for location in self.locations:
            yield {**location, "x_loaded_at": loaded_at}


class BaseClimateStream(BaseAgroStream, RESTStream):
    """Base stream for climate API ingestion by location partition."""

    records_jsonpath = "$."
    primary_keys = ["location_id", "date"]
    replication_key = "date"
    next_page_token_jsonpath = None

    @property
    def request_delay_seconds(self) -> float:
        return float(self.config.get("request_delay_seconds", 0.5))

    @property
    def partitions(self) -> list[dict[str, Any]]:
        return [
            {
                "location_id": loc["location_id"],
                "location_name": loc["location_name"],
                "province_name": loc.get("province_name"),
                "latitude": loc["latitude"],
                "longitude": loc["longitude"],
            }
            for loc in self.locations
        ]

    def get_new_paginator(self) -> BaseAPIPaginator:
        return NoPagination(start_value=None)

    def _apply_request_delay(self) -> None:
        if self.request_delay_seconds > 0:
            time.sleep(self.request_delay_seconds)

    @property
    def resolved_date_range(self) -> tuple[str, str]:
        # Precedence is centralized in utils.resolve_date_range to keep both APIs aligned.
        return resolve_date_range(self.config)


class OpenMeteoDailyStream(BaseClimateStream):
    """Daily climate facts from Open-Meteo archive API."""

    name = "clima_diario_open_meteo"
    path = "/v1/archive"
    url_base = "https://archive-api.open-meteo.com"

    schema = th.PropertiesList(
        th.Property("location_id", th.StringType, required=True),
        th.Property("location_name", th.StringType),
        th.Property("province_name", th.StringType),
        th.Property("latitude", th.NumberType),
        th.Property("longitude", th.NumberType),
        th.Property("date", th.DateType, required=True),
        *[th.Property(var, th.NumberType) for var in DAILY_VARIABLES_OPEN_METEO],
        th.Property("x_source", th.StringType, required=True),
        th.Property("x_source_type", th.StringType, required=True),
        th.Property("x_loaded_at", th.DateTimeType, required=True),
    ).to_dict()

    def get_url_params(
        self,
        context: dict[str, Any] | None,
        next_page_token: Any | None,
    ) -> dict[str, Any]:
        del next_page_token
        if context is None:
            return {}
        start_date, end_date = self.resolved_date_range

        return {
            "latitude": context["latitude"],
            "longitude": context["longitude"],
            "start_date": start_date,
            "end_date": end_date,
            "daily": ",".join(DAILY_VARIABLES_OPEN_METEO),
            "timezone": self.config.get("timezone", "America/Argentina/Buenos_Aires"),
        }

    def parse_response(self, response: Any) -> Iterator[dict[str, Any]]:
        self._apply_request_delay()
        context = response.request.context if hasattr(response.request, "context") else {}
        data = response.json()
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        loaded_at = utc_now_iso()

        for i, day in enumerate(dates):
            record: dict[str, Any] = {"date": day}
            for var in DAILY_VARIABLES_OPEN_METEO:
                values = daily.get(var)
                record[var] = values[i] if values and i < len(values) else None

            if context:
                record.update(context)

            record["x_source"] = "open_meteo_archive"
            record["x_source_type"] = "api"
            record["x_loaded_at"] = loaded_at
            yield record


class NasaPowerDailyStream(BaseClimateStream):
    """Daily climate facts from NASA POWER API."""

    name = "clima_diario_nasa_power"
    path = "/api/temporal/daily/point"
    url_base = "https://power.larc.nasa.gov"

    schema = th.PropertiesList(
        th.Property("location_id", th.StringType, required=True),
        th.Property("location_name", th.StringType),
        th.Property("province_name", th.StringType),
        th.Property("latitude", th.NumberType),
        th.Property("longitude", th.NumberType),
        th.Property("date", th.DateType, required=True),
        *[th.Property(var, th.NumberType) for var in DAILY_VARIABLES_NASA_POWER],
        th.Property("x_source", th.StringType, required=True),
        th.Property("x_source_type", th.StringType, required=True),
        th.Property("x_loaded_at", th.DateTimeType, required=True),
    ).to_dict()

    def get_url_params(
        self,
        context: dict[str, Any] | None,
        next_page_token: Any | None,
    ) -> dict[str, Any]:
        del next_page_token
        if context is None:
            return {}
        start_date, end_date = self.resolved_date_range

        return {
            "community": "AG",
            "parameters": ",".join(DAILY_VARIABLES_NASA_POWER),
            "latitude": context["latitude"],
            "longitude": context["longitude"],
            "start": start_date.replace("-", ""),
            "end": end_date.replace("-", ""),
            "format": "JSON",
        }

    def parse_response(self, response: Any) -> Iterator[dict[str, Any]]:
        self._apply_request_delay()
        context = response.request.context if hasattr(response.request, "context") else {}
        data = response.json()
        params: dict[str, dict[str, Any]] = data.get("properties", {}).get("parameter", {})
        if not params:
            return

        sample_param = next(iter(params.values()))
        loaded_at = utc_now_iso()

        for raw_date in sample_param:
            record: dict[str, Any] = {"date": parse_yyyymmdd(raw_date)}
            for var, values in params.items():
                value = values.get(raw_date)
                record[var] = normalize_nasa_value(value)

            if context:
                record.update(context)

            record["x_source"] = "nasa_power"
            record["x_source_type"] = "api"
            record["x_loaded_at"] = loaded_at
            yield record
