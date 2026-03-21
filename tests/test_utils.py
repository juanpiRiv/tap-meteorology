"""Unit tests for tap_agro.utils."""

from __future__ import annotations

import unittest
from datetime import date
from unittest.mock import patch

from tap_agro.utils import resolve_date_range


class ResolveDateRangeTests(unittest.TestCase):
    """Validate days_back and explicit date precedence."""

    @patch("tap_agro.utils.today_in_timezone", return_value=date(2026, 3, 21))
    def test_days_back_overrides_explicit_dates(self, _mock_today: object) -> None:
        start_date, end_date = resolve_date_range(
            {
                "days_back": 1,
                "start_date": "2020-01-01",
                "end_date": "2020-01-31",
                "timezone": "America/Argentina/Buenos_Aires",
            }
        )
        self.assertEqual(start_date, "2026-03-20")
        self.assertEqual(end_date, "2026-03-20")

    @patch("tap_agro.utils.today_in_timezone", return_value=date(2026, 3, 21))
    def test_explicit_dates_used_when_days_back_missing(self, _mock_today: object) -> None:
        start_date, end_date = resolve_date_range(
            {
                "start_date": "2020-01-01",
                "end_date": "2020-01-31",
                "timezone": "America/Argentina/Buenos_Aires",
            }
        )
        self.assertEqual(start_date, "2020-01-01")
        self.assertEqual(end_date, "2020-01-31")

    @patch("tap_agro.utils.today_in_timezone", return_value=date(2026, 3, 21))
    def test_missing_end_date_defaults_to_today_minus_two(self, _mock_today: object) -> None:
        start_date, end_date = resolve_date_range(
            {
                "start_date": "2020-01-01",
                "timezone": "America/Argentina/Buenos_Aires",
            }
        )
        self.assertEqual(start_date, "2020-01-01")
        self.assertEqual(end_date, "2026-03-19")


if __name__ == "__main__":
    unittest.main()
