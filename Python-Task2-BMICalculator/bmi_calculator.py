"""
Advanced BMI Calculator
========================

A tkinter desktop application that calculates Body Mass Index (BMI),
colour-codes the result by category, supports multiple users, stores every
measurement in a local SQLite database and plots each user's BMI trend over
time with matplotlib.

Author: Sathwik Guntakala
"""

import os
import sqlite3
import datetime as _dt
import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib

# Use the Tk backend so matplotlib figures can be embedded in the window.
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bmi_history.db")

# BMI categories: (upper_bound_exclusive, label, colour).
# The last entry's bound is float("inf") so every value is covered.
BMI_CATEGORIES = [
    (18.5, "Underweight", "#2980b9"),   # blue
    (25.0, "Normal",      "#27ae60"),   # green
    (30.0, "Overweight",  "#f39c12"),   # orange
    (float("inf"), "Obese", "#c0392b"),  # red
]


def classify_bmi(bmi):
    """Return (label, colour) for a numeric BMI value."""
    for upper, label, colour in BMI_CATEGORIES:
        if bmi < upper:
            return label, colour
    # Unreachable because the final bound is infinity, but kept for safety.
    return "Unknown", "#7f8c8d"


# --------------------------------------------------------------------------- #
# Data layer (SQLite)
# --------------------------------------------------------------------------- #

class BMIDatabase:
    """Thin wrapper around the SQLite store with defensive error handling."""

    def __init__(self, path=DB_PATH):
        self.path = path
        self._init_schema()

    def _connect(self):
        # A fresh connection per operation keeps things simple and thread-safe
        # enough for a single-window Tk app.
        return sqlite3.connect(self.path)

    def _init_schema(self):
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS measurements (
                        id         INTEGER PRIMARY KEY AUTOINCREMENT,
                        user       TEXT    NOT NULL,
                        weight_kg  REAL    NOT NULL,
                        height_m   REAL    NOT NULL,
                        bmi        REAL    NOT NULL,
                        category   TEXT    NOT NULL,
                        recorded_at TEXT   NOT NULL
                    )
                    """
                )
        except sqlite3.Error as exc:
            raise RuntimeError(f"Could not initialise the database: {exc}") from exc

    def add_measurement(self, user, weight_kg, height_m, bmi, category):
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO measurements
                        (user, weight_kg, height_m, bmi, category, recorded_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user,
                        weight_kg,
                        height_m,
                        bmi,
                        category,
                        _dt.datetime.now().isoformat(timespec="seconds"),
                    ),
                )
        except sqlite3.Error as exc:
            raise RuntimeError(f"Could not save the measurement: {exc}") from exc

    def list_users(self):
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT DISTINCT user FROM measurements ORDER BY user COLLATE NOCASE"
                ).fetchall()
            return [r[0] for r in rows]
        except sqlite3.Error as exc:
            raise RuntimeError(f"Could not read the user list: {exc}") from exc

    def history_for(self, user):
        """Return a list of (recorded_at, bmi, category) rows, oldest first."""
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT recorded_at, bmi, category
                    FROM measurements
                    WHERE user = ?
                    ORDER BY recorded_at ASC, id ASC
                    """,
                    (user,),
                ).fetchall()
            return rows
        except sqlite3.Error as exc:
            raise RuntimeError(f"Could not read history for {user!r}: {exc}") from exc


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

class ValidationError(Exception):
    """Raised when user input cannot be turned into a valid measurement."""


def parse_positive_float(raw, field_name, lo, hi):
    """Parse `raw` into a float in (lo, hi], raising ValidationError otherwise."""
    text = (raw or "").strip()
    if not text:
        raise ValidationError(f"{field_name} is required.")
    try:
        value = float(text)
    except ValueError:
        raise ValidationError(f"{field_name} must be a number.")
    if value != value:  # NaN check
        raise ValidationError(f"{field_name} must be a real number.")
    if value <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    if not (lo < value <= hi):
        raise ValidationError(
            f"{field_name} must be between {lo} and {hi}."
        )
    return value


def compute_bmi(weight_kg, height_m):
    """BMI = weight (kg) / height (m)^2."""
    return weight_kg / (height_m ** 2)


# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #

class BMICalculatorApp(tk.Tk):

    HEIGHT_UNITS = {"Metres (m)": 1.0, "Centimetres (cm)": 0.01}

    def __init__(self, db=None):
        super().__init__()
        self.db = db or BMIDatabase()

        self.title("Advanced BMI Calculator")
        self.geometry("760x620")
        self.minsize(680, 560)
        self.configure(padx=16, pady=16)

        self._build_widgets()
        self._refresh_user_list()

    # -- layout ------------------------------------------------------------- #

    def _build_widgets(self):
        header = ttk.Label(
            self, text="Advanced BMI Calculator", font=("Segoe UI", 18, "bold")
        )
        header.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        # User selection / entry (multi-user support).
        ttk.Label(self, text="User:").grid(row=1, column=0, sticky="w", pady=4)
        self.user_var = tk.StringVar()
        self.user_combo = ttk.Combobox(self, textvariable=self.user_var, width=24)
        self.user_combo.grid(row=1, column=1, sticky="w", pady=4)
        self.user_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_graph())

        # Weight.
        ttk.Label(self, text="Weight (kg):").grid(row=2, column=0, sticky="w", pady=4)
        self.weight_var = tk.StringVar()
        ttk.Entry(self, textvariable=self.weight_var, width=16).grid(
            row=2, column=1, sticky="w", pady=4
        )

        # Height + unit selector.
        ttk.Label(self, text="Height:").grid(row=3, column=0, sticky="w", pady=4)
        self.height_var = tk.StringVar()
        ttk.Entry(self, textvariable=self.height_var, width=16).grid(
            row=3, column=1, sticky="w", pady=4
        )
        self.unit_var = tk.StringVar(value="Metres (m)")
        ttk.Combobox(
            self,
            textvariable=self.unit_var,
            values=list(self.HEIGHT_UNITS.keys()),
            state="readonly",
            width=18,
        ).grid(row=3, column=2, sticky="w", pady=4, padx=(8, 0))

        # Calculate button.
        self.calc_btn = ttk.Button(self, text="Calculate BMI", command=self.on_calculate)
        self.calc_btn.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 14))

        # Colour-coded result label.
        self.result_var = tk.StringVar(value="Enter your details and press Calculate.")
        self.result_label = tk.Label(
            self,
            textvariable=self.result_var,
            font=("Segoe UI", 13, "bold"),
            fg="#2c3e50",
            justify="left",
            anchor="w",
        )
        self.result_label.grid(row=5, column=0, columnspan=4, sticky="we", pady=(0, 12))

        # Embedded matplotlib trend graph.
        self.figure = Figure(figsize=(6.6, 3.0), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().grid(
            row=6, column=0, columnspan=4, sticky="nsew", pady=(4, 0)
        )

        self.columnconfigure(3, weight=1)
        self.rowconfigure(6, weight=1)

    # -- behaviour ---------------------------------------------------------- #

    def _refresh_user_list(self):
        try:
            users = self.db.list_users()
        except RuntimeError as exc:
            messagebox.showerror("Database error", str(exc))
            users = []
        self.user_combo["values"] = users
        if users and not self.user_var.get():
            self.user_var.set(users[0])
        self._update_graph()

    def on_calculate(self):
        user = (self.user_var.get() or "").strip()
        try:
            if not user:
                raise ValidationError("Please enter or select a user name.")
            weight = parse_positive_float(self.weight_var.get(), "Weight (kg)", 0, 650)
            raw_height = parse_positive_float(
                self.height_var.get(), "Height", 0, 300
            )
        except ValidationError as exc:
            messagebox.showwarning("Invalid input", str(exc))
            return

        # Convert height to metres according to the selected unit.
        height_m = raw_height * self.HEIGHT_UNITS[self.unit_var.get()]
        if not (0.5 <= height_m <= 2.6):
            messagebox.showwarning(
                "Invalid input",
                "Height looks out of range. Please check the value and unit.",
            )
            return

        bmi = compute_bmi(weight, height_m)
        label, colour = classify_bmi(bmi)

        try:
            self.db.add_measurement(user, weight, height_m, bmi, label)
        except RuntimeError as exc:
            messagebox.showerror("Database error", str(exc))
            return

        self.result_var.set(f"BMI: {bmi:.1f}   \u2192   {label}")
        self.result_label.configure(fg=colour)

        # Make sure a newly added user shows up in the dropdown.
        self._refresh_user_list()
        self.user_var.set(user)
        self._update_graph()

    def _update_graph(self):
        user = (self.user_var.get() or "").strip()
        self.ax.clear()

        if not user:
            self.ax.set_title("Select a user to see their BMI trend")
            self.canvas.draw()
            return

        try:
            rows = self.db.history_for(user)
        except RuntimeError as exc:
            messagebox.showerror("Database error", str(exc))
            rows = []

        if not rows:
            self.ax.set_title(f"No measurements yet for {user}")
            self.canvas.draw()
            return

        times = [_dt.datetime.fromisoformat(r[0]) for r in rows]
        bmis = [r[1] for r in rows]

        self.ax.plot(times, bmis, marker="o", linewidth=1.8, color="#34495e")

        # Shade the healthy BMI band for context.
        self.ax.axhspan(18.5, 25.0, color="#27ae60", alpha=0.12)

        # Colour each point by its category.
        for t, b in zip(times, bmis):
            _, colour = classify_bmi(b)
            self.ax.plot(t, b, marker="o", color=colour, markersize=8)

        self.ax.set_title(f"BMI trend \u2014 {user}")
        self.ax.set_ylabel("BMI")
        self.ax.grid(True, linestyle="--", alpha=0.4)
        self.figure.autofmt_xdate(rotation=30)
        self.figure.tight_layout()
        self.canvas.draw()


def main():
    app = BMICalculatorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
