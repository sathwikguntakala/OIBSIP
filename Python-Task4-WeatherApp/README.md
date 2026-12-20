# Python Task 4 — Weather App

**Author: Sathwik Guntakala**

A tkinter desktop weather application powered by the
[OpenWeatherMap](https://openweathermap.org/api) API. Enter a city or ZIP code
and see current conditions, a short-term forecast and a 5-day outlook, complete
with weather icons and a Celsius/Fahrenheit toggle.

## What it does

You type a city name or ZIP code (or let the app detect your location from your
IP) and click **Get Weather**. The app calls OpenWeatherMap, parses the JSON and
displays the temperature in °C and °F, humidity, the condition description and
wind speed, plus upcoming and 5-day forecasts with icons. Every error — a bad
city, a network timeout, a missing or invalid API key — is shown inside the
window, never printed to the terminal.

## Features

### Beginner
- Enter a **city name or ZIP code**.
- Calls OpenWeatherMap and parses the JSON response.
- Shows **temperature in °C and °F** (toggle), **humidity %**, **condition
  description** and **wind speed**.
- Handles errors: city not found, network timeout, invalid API key.
- Rejects empty input.

### Advanced
- GUI with a city field, **Get Weather** button and a results panel.
- **Weather icons** loaded from OpenWeatherMap's icon URLs.
- **Short-term forecast** for the next few hours.
- **5-day outlook** built from the free **5-day / 3-hour** forecast endpoint
  (min/max per day with a representative icon).
- **Celsius/Fahrenheit toggle** that re-renders without re-fetching.
- **Bonus:** detect your location from your IP via `ipinfo.io`
  ("Use my location").
- All error messages are shown **inside the GUI**.

> **Free-tier note:** OpenWeatherMap's free plan offers a 5-day / 3-hour
> forecast, not a true hourly one. The "Next hours" panel therefore uses the
> 3-hour steps that fall within the next 6 hours, and the daily outlook is
> aggregated from those same 3-hour steps.

## Architecture

- `weather_api.py` — all API calls and JSON parsing. The network functions
  (`fetch_*`, `detect_city_by_ip`) are separate from the **pure** functions
  (`parse_*`, `upcoming_hours`, `daily_summary`, `build_query_params`,
  `map_http_error`), which are what the tests exercise.
- `weather_app.py` — the tkinter GUI. It only renders already-parsed data.
- `test_weather_api.py` — unit tests using embedded sample JSON; **no real
  network calls**.

## Project structure

```
Python-Task4-WeatherApp/
├── weather_app.py          # tkinter GUI
├── weather_api.py          # API access + parsing (network vs pure split)
├── test_weather_api.py     # unit tests with sample JSON (offline)
├── requirements.txt
├── .env.example            # copy to .env and add your API key
├── .gitignore
├── README.md
└── screenshots/
```

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   `tkinter` ships with most Python installs; on some Linux distros install it
   with `sudo apt install python3-tk`.

2. Get a free API key from <https://openweathermap.org/api>.

3. Create your `.env` from the template and add the key:

   ```bash
   cp .env.example .env
   # then edit .env and set OPENWEATHER_API_KEY=...
   ```

   `.env` is git-ignored and is never committed.

## How to run

```bash
python weather_app.py
```

## Running the tests

```bash
python -m unittest -v
```

The tests run fully offline — they parse sample JSON and make no network calls.

## Screenshots

**Main window** — initial state before any search:

![Main window](screenshots/main_window.png)

**Results** — current conditions, next-hours and 5-day panels. The weather
*values* here come from a sample response (no API key was configured when
capturing), while the **icons are the real OpenWeatherMap icons**:

![Sample results](screenshots/sample_results.png)

**Error handling** — an error shown inside the window (here: no API key set):

![Error handling](screenshots/error_handling.png)

> The weather values in the results shot are sample data because no API key was
> configured at capture time. Add a valid `OPENWEATHER_API_KEY` to `.env` and
> the same panels fill with live data.
