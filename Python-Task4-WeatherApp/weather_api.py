"""
Weather data access and parsing.

This module talks to the OpenWeatherMap API and turns its JSON into simple
dictionaries. Network code (the ``fetch_*`` functions) is kept separate from the
pure parsing/transform functions (``parse_*``, ``upcoming_hours``,
``daily_summary``, ``build_query_params``) so the parsing can be unit tested with
sample JSON and no real network calls.

Third-party libraries (requests, python-dotenv) are imported lazily inside the
functions that need them, so this module can be imported — and its pure
functions tested — using only the standard library.

Author: Sathwik Guntakala
"""

import os
from collections import OrderedDict
from datetime import datetime, timezone

CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
IP_LOOKUP_URL = "https://ipinfo.io/json"
ICON_URL = "https://openweathermap.org/img/wn/{}@2x.png"

DEFAULT_TIMEOUT = 10


class WeatherError(Exception):
    """A user-facing error. Its message is safe to show in the GUI."""


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

def load_api_key():
    """Load OPENWEATHER_API_KEY from a .env file next to this module (or env)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    except ImportError:
        pass  # python-dotenv not installed; fall back to the real environment
    return os.getenv("OPENWEATHER_API_KEY")


# --------------------------------------------------------------------------- #
# Pure helpers (unit tested)
# --------------------------------------------------------------------------- #

def c_to_f(celsius):
    """Convert Celsius to Fahrenheit, rounded to one decimal."""
    return round(celsius * 9 / 5 + 32, 1)


def build_query_params(query):
    """Build the location query params for OpenWeatherMap.

    A purely numeric value (optionally ``12345,us``) is treated as a ZIP code;
    anything else is treated as a city name. Raises :class:`WeatherError` on
    empty input.
    """
    q = (query or "").strip()
    if not q:
        raise WeatherError("Please enter a city name or ZIP code.")
    first = q.split(",")[0].strip()
    if first.isdigit():
        return {"zip": q if "," in q else f"{q},us"}
    return {"q": q}


def map_http_error(status_code):
    """Map an HTTP status code to a friendly, user-facing message."""
    if status_code == 401:
        return "Invalid API key. Check OPENWEATHER_API_KEY in your .env file."
    if status_code == 404:
        return "City or ZIP code not found. Please check your spelling."
    if status_code == 429:
        return "Too many requests. Please wait a moment and try again."
    return f"Weather service error (HTTP {status_code}). Please try again later."


def parse_current_weather(data):
    """Turn a /weather JSON response into a flat dict."""
    main = data.get("main", {})
    weather = (data.get("weather") or [{}])[0]
    wind = data.get("wind", {})
    sys = data.get("sys", {})
    temp_c = main.get("temp")
    feels_c = main.get("feels_like")
    return {
        "name": data.get("name", ""),
        "country": sys.get("country", ""),
        "temp_c": temp_c,
        "temp_f": c_to_f(temp_c) if temp_c is not None else None,
        "feels_c": feels_c,
        "feels_f": c_to_f(feels_c) if feels_c is not None else None,
        "humidity": main.get("humidity"),
        "description": (weather.get("description") or "").title(),
        "icon": weather.get("icon"),
        "wind_ms": wind.get("speed"),
    }


def parse_forecast_list(data):
    """Normalise the ``list`` of a /forecast response into flat dicts."""
    out = []
    for item in data.get("list", []):
        main = item.get("main", {})
        weather = (item.get("weather") or [{}])[0]
        wind = item.get("wind", {})
        temp_c = main.get("temp")
        out.append({
            "dt": item.get("dt"),
            "dt_txt": item.get("dt_txt"),
            "temp_c": temp_c,
            "temp_f": c_to_f(temp_c) if temp_c is not None else None,
            "humidity": main.get("humidity"),
            "description": (weather.get("description") or "").title(),
            "icon": weather.get("icon"),
            "wind_ms": wind.get("speed"),
        })
    return out


def parse_forecast(data):
    """Return ``(entries, timezone_offset_seconds, city_name)`` for a forecast."""
    city = data.get("city", {})
    return parse_forecast_list(data), city.get("timezone", 0), city.get("name", "")


def upcoming_hours(entries, now, hours=6):
    """Forecast entries whose timestamp falls within the next ``hours`` hours."""
    end = now + hours * 3600
    return [e for e in entries
            if e.get("dt") is not None and now < e["dt"] <= end]


def daily_summary(entries, tz_offset=0, days=5):
    """Collapse 3-hourly entries into up to ``days`` per-day summaries.

    Days are grouped by *local* date (using ``tz_offset`` seconds). For each day
    the min/max temperature is taken across its entries and the icon/description
    nearest local noon is used as representative.
    """
    groups = OrderedDict()
    for e in entries:
        if e.get("dt") is None:
            continue
        # Shift the epoch by the city's offset and read it in UTC, which yields
        # the local wall-clock date/hour without a deprecated naive conversion.
        local = datetime.fromtimestamp(e["dt"] + tz_offset, tz=timezone.utc)
        groups.setdefault(local.date().isoformat(), []).append((local, e))

    summary = []
    for date_key, items in list(groups.items())[:days]:
        temps = [it[1]["temp_c"] for it in items if it[1]["temp_c"] is not None]
        representative = min(items, key=lambda it: abs(it[0].hour - 12))[1]
        summary.append({
            "date": date_key,
            "temp_min_c": min(temps) if temps else None,
            "temp_max_c": max(temps) if temps else None,
            "description": representative["description"],
            "icon": representative["icon"],
        })
    return summary


# --------------------------------------------------------------------------- #
# Network (not unit tested — no real calls in the test suite)
# --------------------------------------------------------------------------- #

def _get_json(url, params=None, timeout=DEFAULT_TIMEOUT):
    """GET ``url`` and return parsed JSON, translating failures to WeatherError."""
    try:
        import requests
    except ImportError as exc:  # pragma: no cover
        raise WeatherError("The 'requests' library is not installed.") from exc

    try:
        response = requests.get(url, params=params, timeout=timeout)
    except requests.exceptions.Timeout as exc:
        raise WeatherError("The request timed out. Check your connection and retry.") from exc
    except requests.exceptions.ConnectionError as exc:
        raise WeatherError("Network error. Please check your internet connection.") from exc
    except requests.exceptions.RequestException as exc:
        raise WeatherError(f"Could not reach the weather service: {exc}") from exc

    if response.status_code != 200:
        raise WeatherError(map_http_error(response.status_code))

    try:
        return response.json()
    except ValueError as exc:
        raise WeatherError("Received an unreadable response from the service.") from exc


def fetch_current(query, api_key, timeout=DEFAULT_TIMEOUT):
    """Fetch and parse current weather for a city/ZIP (always metric units)."""
    params = build_query_params(query)
    params.update(appid=api_key, units="metric")
    return parse_current_weather(_get_json(CURRENT_URL, params, timeout))


def fetch_forecast(query, api_key, timeout=DEFAULT_TIMEOUT):
    """Fetch the 5-day/3-hour forecast; returns ``(entries, tz_offset, city)``."""
    params = build_query_params(query)
    params.update(appid=api_key, units="metric")
    return parse_forecast(_get_json(FORECAST_URL, params, timeout))


def detect_city_by_ip(timeout=DEFAULT_TIMEOUT):
    """Best-effort city detection from the caller's IP via ipinfo.io."""
    data = _get_json(IP_LOOKUP_URL, timeout=timeout)
    city = data.get("city")
    if not city:
        raise WeatherError("Could not detect your location automatically.")
    return city
