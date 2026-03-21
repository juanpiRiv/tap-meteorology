"""Constants used by tap-agro streams."""

from __future__ import annotations

DAILY_VARIABLES_OPEN_METEO: list[str] = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "precipitation_sum",
    "rain_sum",
    "snowfall_sum",
    "precipitation_hours",
    "relative_humidity_2m_mean",
    "shortwave_radiation_sum",
    "windspeed_10m_max",
    "windgusts_10m_max",
    "winddirection_10m_dominant",
    "et0_fao_evapotranspiration",
]

DAILY_VARIABLES_NASA_POWER: list[str] = [
    "T2M_MAX",
    "T2M_MIN",
    "T2M",
    "T2MDEW",
    "T2MWET",
    "TS",
    "PRECTOTCORR",
    "RH2M",
    "QV2M",
    "ALLSKY_SFC_SW_DWN",
    "CLRSKY_SFC_SW_DWN",
    "WS2M",
    "WS2M_MAX",
    "WD2M",
    "PS",
    "CLOUD_AMT",
]
