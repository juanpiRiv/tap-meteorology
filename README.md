# tap-agro

`tap-agro` is a Singer tap built with the Meltano Singer SDK to ingest Argentine agro-climate data.

## Streams

- `locations`
- `clima_diario_open_meteo`
- `clima_diario_nasa_power`

## Config

- `start_date` (YYYY-MM-DD)
- `end_date` (YYYY-MM-DD)
- `timezone`
- `location_catalog_path` (CSV, JSON, JSONL)
- `locations` (inline list fallback)
- `province_filter`
- `location_ids_filter`
- `use_nasa_power`
- `use_open_meteo`
- `request_delay_seconds`

## Usage

```bash
pip install -e .
tap-agro --config config.json --discover
```
