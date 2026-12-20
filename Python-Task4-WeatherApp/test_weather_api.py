"""
Unit tests for weather_api parsing and transforms.

These tests use embedded sample JSON only — there are no real network calls.

Run with:
    python -m unittest -v
"""

import unittest

import weather_api as wa


# --------------------------------------------------------------------------- #
# Sample JSON (trimmed but structurally faithful OpenWeatherMap responses)
# --------------------------------------------------------------------------- #

SAMPLE_CURRENT = {
    "name": "London",
    "sys": {"country": "GB"},
    "weather": [{"description": "scattered clouds", "icon": "03d"}],
    "main": {"temp": 12.3, "feels_like": 11.0, "humidity": 68},
    "wind": {"speed": 3.2},
}

# 3-hourly entries starting 2024-01-01 00:00:00 UTC (dt = 1704067200),
# spanning into 2024-01-02. tz offset 0 keeps local == UTC for the tests.
_BASE = 1704067200
_STEP = 10800  # 3 hours


def _entry(i, temp, desc, icon):
    return {
        "dt": _BASE + i * _STEP,
        "dt_txt": "",
        "main": {"temp": temp, "humidity": 50},
        "weather": [{"description": desc, "icon": icon}],
        "wind": {"speed": 2.0},
    }


SAMPLE_FORECAST = {
    "city": {"name": "London", "timezone": 0},
    "list": [
        _entry(0, 5, "clear sky", "01n"),
        _entry(1, 4, "clear sky", "01n"),
        _entry(2, 6, "few clouds", "02d"),
        _entry(3, 8, "few clouds", "02d"),
        _entry(4, 10, "light rain", "10d"),    # 12:00 day1 -> representative
        _entry(5, 9, "light rain", "10d"),
        _entry(6, 7, "overcast clouds", "04d"),
        _entry(7, 5, "overcast clouds", "04n"),
        _entry(8, 3, "clear sky", "01n"),       # day2 00:00
        _entry(9, 2, "clear sky", "01n"),
        _entry(10, 4, "few clouds", "02d"),
        _entry(11, 6, "clear sky", "01d"),
        _entry(12, 8, "clear sky", "01d"),      # 12:00 day2 -> representative
    ],
}


class CurrentWeatherTests(unittest.TestCase):

    def setUp(self):
        self.parsed = wa.parse_current_weather(SAMPLE_CURRENT)

    def test_basic_fields(self):
        self.assertEqual(self.parsed["name"], "London")
        self.assertEqual(self.parsed["country"], "GB")
        self.assertEqual(self.parsed["humidity"], 68)
        self.assertEqual(self.parsed["wind_ms"], 3.2)
        self.assertEqual(self.parsed["icon"], "03d")

    def test_description_is_title_cased(self):
        self.assertEqual(self.parsed["description"], "Scattered Clouds")

    def test_fahrenheit_conversion(self):
        self.assertEqual(self.parsed["temp_c"], 12.3)
        self.assertEqual(self.parsed["temp_f"], 54.1)  # 12.3*9/5+32 = 54.14

    def test_missing_fields_do_not_crash(self):
        parsed = wa.parse_current_weather({})
        self.assertIsNone(parsed["temp_c"])
        self.assertIsNone(parsed["temp_f"])
        self.assertEqual(parsed["description"], "")


class ConversionTests(unittest.TestCase):

    def test_c_to_f(self):
        self.assertEqual(wa.c_to_f(0), 32.0)
        self.assertEqual(wa.c_to_f(100), 212.0)
        self.assertEqual(wa.c_to_f(-40), -40.0)


class QueryParamTests(unittest.TestCase):

    def test_city_name(self):
        self.assertEqual(wa.build_query_params("London"), {"q": "London"})

    def test_zip_defaults_to_us(self):
        self.assertEqual(wa.build_query_params("10001"), {"zip": "10001,us"})

    def test_zip_with_country(self):
        self.assertEqual(wa.build_query_params("75001,fr"), {"zip": "75001,fr"})

    def test_empty_input_rejected(self):
        for bad in ("", "   ", None):
            with self.assertRaises(wa.WeatherError):
                wa.build_query_params(bad)


class HttpErrorTests(unittest.TestCase):

    def test_known_codes(self):
        self.assertIn("API key", wa.map_http_error(401))
        self.assertIn("not found", wa.map_http_error(404))
        self.assertIn("Too many", wa.map_http_error(429))

    def test_unknown_code(self):
        self.assertIn("500", wa.map_http_error(500))


class ForecastTests(unittest.TestCase):

    def setUp(self):
        self.entries, self.tz, self.city = wa.parse_forecast(SAMPLE_FORECAST)

    def test_forecast_parsing(self):
        self.assertEqual(self.city, "London")
        self.assertEqual(self.tz, 0)
        self.assertEqual(len(self.entries), 13)
        first = self.entries[0]
        self.assertEqual(first["temp_c"], 5)
        self.assertEqual(first["temp_f"], wa.c_to_f(5))
        self.assertEqual(first["icon"], "01n")

    def test_upcoming_hours_next_6(self):
        # From 00:00, the next 6 hours covers the 03:00 and 06:00 entries.
        result = wa.upcoming_hours(self.entries, now=_BASE, hours=6)
        self.assertEqual([e["dt"] for e in result],
                         [_BASE + _STEP, _BASE + 2 * _STEP])

    def test_upcoming_hours_excludes_now_and_past(self):
        result = wa.upcoming_hours(self.entries, now=_BASE, hours=6)
        self.assertTrue(all(e["dt"] > _BASE for e in result))

    def test_daily_summary_groups_by_day(self):
        days = wa.daily_summary(self.entries, tz_offset=0, days=5)
        self.assertEqual(len(days), 2)

        day1, day2 = days
        self.assertEqual(day1["date"], "2024-01-01")
        self.assertEqual(day1["temp_min_c"], 4)
        self.assertEqual(day1["temp_max_c"], 10)
        self.assertEqual(day1["icon"], "10d")           # noon representative
        self.assertEqual(day1["description"], "Light Rain")

        self.assertEqual(day2["date"], "2024-01-02")
        self.assertEqual(day2["temp_min_c"], 2)
        self.assertEqual(day2["temp_max_c"], 8)
        self.assertEqual(day2["icon"], "01d")

    def test_daily_summary_respects_limit(self):
        self.assertEqual(len(wa.daily_summary(self.entries, days=1)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
