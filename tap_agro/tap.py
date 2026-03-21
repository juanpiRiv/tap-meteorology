"""Tap entry point for tap-agro."""

from __future__ import annotations

from singer_sdk import Tap
from singer_sdk import typing as th
from singer_sdk.streams import Stream

from tap_agro.streams import LocationsStream, NasaPowerDailyStream, OpenMeteoDailyStream


class TapAgro(Tap):
    """Singer tap for Argentine agro-climate ingestion."""

    name = "tap-agro"

    config_jsonschema = th.PropertiesList(
        th.Property("start_date", th.DateType),
        th.Property("end_date", th.DateType),
        th.Property("days_back", th.IntegerType, minimum=0),
        th.Property("timezone", th.StringType, default="America/Argentina/Buenos_Aires"),
        th.Property("location_catalog_path", th.StringType),
        th.Property(
            "locations",
            th.ArrayType(
                th.ObjectType(
                    th.Property("location_id", th.StringType, required=True),
                    th.Property("location_name", th.StringType, required=True),
                    th.Property("province_name", th.StringType),
                    th.Property("department_name", th.StringType),
                    th.Property("municipality_name", th.StringType),
                    th.Property("latitude", th.NumberType, required=True),
                    th.Property("longitude", th.NumberType, required=True),
                    th.Property("elevation", th.NumberType),
                    th.Property("country_code", th.StringType),
                    th.Property("is_active", th.BooleanType),
                )
            ),
        ),
        th.Property("province_filter", th.ArrayType(th.StringType)),
        th.Property("location_ids_filter", th.ArrayType(th.StringType)),
        th.Property("use_nasa_power", th.BooleanType, default=True),
        th.Property("use_open_meteo", th.BooleanType, default=True),
        th.Property("request_delay_seconds", th.NumberType, default=0.5),
    ).to_dict()

    def discover_streams(self) -> list[Stream]:
        streams: list[Stream] = [LocationsStream(tap=self)]

        if self.config.get("use_open_meteo", True):
            streams.append(OpenMeteoDailyStream(tap=self))
        if self.config.get("use_nasa_power", True):
            streams.append(NasaPowerDailyStream(tap=self))

        return streams


if __name__ == "__main__":
    TapAgro.cli()
