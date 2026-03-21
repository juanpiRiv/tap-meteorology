# tap-agro

`tap-agro` is a Singer tap built with the Meltano Singer SDK to ingest Argentine agro-climate data.

## Streams

- `locations`
- `clima_diario_open_meteo`
- `clima_diario_nasa_power`

## Config

- `start_date` (YYYY-MM-DD)
- `end_date` (YYYY-MM-DD)
- `days_back` (optional integer >= 0; `1` = yesterday in configured timezone)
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

## Daily scheduling with `days_back`

Use `days_back: 1` for a daily run that ingests exactly yesterday (single calendar day) in
the configured timezone:

```yaml
plugins:
  extractors:
    - name: tap-agro
      config:
        days_back: 1
        timezone: America/Argentina/Buenos_Aires
        use_open_meteo: true
        use_nasa_power: true
```

Date precedence:
- If `days_back` is set, it overrides `start_date`/`end_date` and resolves a single-day window.
- If both `start_date` and `end_date` are set, they are used as-is.
- If one bound is missing, the missing side defaults to `today - 2 days` in configured timezone.
