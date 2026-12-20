# Python Task 2 — Advanced BMI Calculator

**Author: Sathwik Guntakala**

An advanced-tier BMI (Body Mass Index) calculator built with Python. It
provides a desktop GUI, colour-coded health categories, multi-user support,
persistent history in a local SQLite database, and a matplotlib graph that
plots each user's BMI trend over time.

## Features

- **Tkinter GUI** with weight and height inputs and a **Calculate** button.
- **Height unit selector** (metres or centimetres) for convenience.
- **Colour-coded results** by BMI category:
  - Underweight — blue
  - Normal — green
  - Overweight — orange
  - Obese — red
- **Multi-user support** — pick an existing user or type a new name; each
  user's measurements are tracked separately.
- **Persistent history** stored in a local **SQLite** database
  (`bmi_history.db`, created automatically next to the script).
- **BMI trend graph** rendered inline with **matplotlib**, with the healthy
  band shaded and each point coloured by its category.
- **Input validation** — rejects empty, non-numeric, zero, negative and
  out-of-range values, with clear messages.
- **Database error handling** — SQLite failures are caught and surfaced as
  friendly dialogs instead of crashing the app.

## Requirements

- Python 3.8+
- [`matplotlib`](https://matplotlib.org/)
- `tkinter` (bundled with most Python installations; on some Linux distros
  install it separately, e.g. `sudo apt install python3-tk`)

Install the Python dependency:

```bash
pip install -r requirements.txt
```

## How to run

From inside the `Python-Task2-BMICalculator/` folder:

```bash
python bmi_calculator.py
```

Then:

1. Enter a **user name** (or choose an existing one from the dropdown).
2. Enter your **weight** in kilograms.
3. Enter your **height** and select the matching unit (m or cm).
4. Click **Calculate BMI**.

The result appears colour-coded, the measurement is saved to the database,
and the trend graph updates to include the new entry. Selecting a different
user from the dropdown switches the graph to that user's history.

## How BMI is calculated

```
BMI = weight (kg) / height (m)^2
```

| BMI range      | Category     |
| -------------- | ------------ |
| below 18.5     | Underweight  |
| 18.5 – 24.9    | Normal       |
| 25.0 – 29.9    | Overweight   |
| 30.0 and above | Obese        |

## Project structure

```
Python-Task2-BMICalculator/
├── bmi_calculator.py     # Application (GUI, SQLite layer, validation, graph)
├── requirements.txt      # Python dependencies
├── README.md             # This file
├── bmi_history.db        # SQLite database (created on first run)
└── screenshots/          # UI screenshots
```

## Screenshots

**Main window** — user selector, inputs, and the loaded BMI trend:

![Main window](screenshots/main_window.png)

**Colour-coded result** — a healthy BMI shown in green after calculating:

![Colour-coded result](screenshots/result.png)

**BMI trend graph** — points coloured by category with the healthy band shaded:

![BMI trend graph](screenshots/trend_graph.png)
