"""
Weather App (GUI)
=================

A tkinter desktop weather app backed by OpenWeatherMap. It shows current
conditions, a short-term forecast and a 5-day outlook, with weather icons, a
Celsius/Fahrenheit toggle and optional IP-based location detection.

All network and parsing logic lives in :mod:`weather_api`; this file only builds
the interface and renders already-parsed data. Every error is shown inside the
window (never printed to the terminal).

Note: OpenWeatherMap's free tier provides a 5-day / 3-hour forecast, so the
"next hours" panel uses 3-hour steps and the daily outlook is aggregated from
those steps.

Author: Sathwik Guntakala
"""

import io
import tkinter as tk
from datetime import datetime, timezone
from tkinter import ttk

import weather_api as wa

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

try:
    from PIL import Image, ImageTk
except ImportError:  # pragma: no cover
    Image = ImageTk = None


class WeatherApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Weather App")
        self.geometry("720x640")
        self.minsize(680, 600)
        self.configure(padx=16, pady=16, bg="#f4f6f8")

        self.unit_var = tk.StringVar(value="C")
        self.city_var = tk.StringVar()

        # Cached state so the C/F toggle re-renders without re-fetching.
        self._current = None
        self._hourly = []
        self._daily = []
        self._icon_cache = {}      # icon_code|size -> PhotoImage (kept referenced)

        self._build_widgets()

    # -- layout ------------------------------------------------------------- #

    def _build_widgets(self):
        top = tk.Frame(self, bg="#f4f6f8")
        top.pack(fill="x")

        tk.Label(top, text="City or ZIP:", bg="#f4f6f8").pack(side="left")
        entry = ttk.Entry(top, textvariable=self.city_var, width=24)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda _e: self.on_get_weather())

        ttk.Button(top, text="Get Weather", command=self.on_get_weather).pack(side="left", padx=4)
        ttk.Button(top, text="Use my location", command=self.on_use_location).pack(side="left", padx=4)

        toggle = tk.Frame(top, bg="#f4f6f8")
        toggle.pack(side="right")
        ttk.Radiobutton(toggle, text="\u00b0C", value="C", variable=self.unit_var,
                        command=self._render).pack(side="left")
        ttk.Radiobutton(toggle, text="\u00b0F", value="F", variable=self.unit_var,
                        command=self._render).pack(side="left")

        # Error / status line (shown inside the GUI).
        self.status_var = tk.StringVar(value="")
        self.status_label = tk.Label(self, textvariable=self.status_var, bg="#f4f6f8",
                                     fg="#c0392b", anchor="w", wraplength=680,
                                     font=("Segoe UI", 10, "bold"))
        self.status_label.pack(fill="x", pady=(8, 4))

        # Current conditions.
        self.current_frame = tk.Frame(self, bg="white", bd=1, relief="solid")
        self.current_frame.pack(fill="x", pady=6)
        self.current_icon = tk.Label(self.current_frame, bg="white")
        self.current_icon.grid(row=0, column=0, rowspan=2, padx=12, pady=12)
        self.current_temp = tk.Label(self.current_frame, bg="white",
                                     font=("Segoe UI", 28, "bold"))
        self.current_temp.grid(row=0, column=1, sticky="w", pady=(12, 0))
        self.current_desc = tk.Label(self.current_frame, bg="white",
                                     font=("Segoe UI", 12))
        self.current_desc.grid(row=1, column=1, sticky="w")
        self.current_details = tk.Label(self.current_frame, bg="white",
                                        font=("Segoe UI", 10), fg="#555", justify="left")
        self.current_details.grid(row=0, column=2, rowspan=2, sticky="w", padx=24)

        # Hourly (next hours, 3-hour steps).
        tk.Label(self, text="Next hours", bg="#f4f6f8",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 0))
        self.hourly_frame = tk.Frame(self, bg="#f4f6f8")
        self.hourly_frame.pack(fill="x", pady=4)

        # Daily (5-day outlook).
        tk.Label(self, text="5-day outlook", bg="#f4f6f8",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 0))
        self.daily_frame = tk.Frame(self, bg="#f4f6f8")
        self.daily_frame.pack(fill="x", pady=4)

    # -- actions ------------------------------------------------------------ #

    def show_error(self, message):
        self.status_var.set(message)
        self.status_label.configure(fg="#c0392b")

    def show_info(self, message):
        self.status_var.set(message)
        self.status_label.configure(fg="#2c7a2c")

    def clear_status(self):
        self.status_var.set("")

    def on_get_weather(self):
        self.clear_status()
        query = self.city_var.get()
        try:
            wa.build_query_params(query)  # validates non-empty input early
        except wa.WeatherError as exc:
            self.show_error(str(exc))
            return

        api_key = wa.load_api_key()
        if not api_key:
            self.show_error(
                "API key not found. Copy .env.example to .env and set "
                "OPENWEATHER_API_KEY."
            )
            return

        self.show_info("Loading\u2026")
        self.update_idletasks()
        try:
            current = wa.fetch_current(query, api_key)
            entries, tz_offset, _city = wa.fetch_forecast(query, api_key)
        except wa.WeatherError as exc:
            self.show_error(str(exc))
            return

        self.clear_status()
        self.set_data(
            current=current,
            hourly=wa.upcoming_hours(entries, now=self._now(), hours=6),
            daily=wa.daily_summary(entries, tz_offset=tz_offset, days=5),
        )

    def on_use_location(self):
        self.clear_status()
        try:
            city = wa.detect_city_by_ip()
        except wa.WeatherError as exc:
            self.show_error(str(exc))
            return
        self.city_var.set(city)
        self.on_get_weather()

    @staticmethod
    def _now():
        return int(datetime.now(tz=timezone.utc).timestamp())

    # -- rendering ---------------------------------------------------------- #

    def set_data(self, current, hourly, daily):
        """Store parsed data and render it (also reused by offline previews)."""
        self._current = current
        self._hourly = hourly or []
        self._daily = daily or []
        self._render()

    def _temp_text(self, item):
        if item is None or item.get("temp_c") is None:
            return "--"
        value = item["temp_c"] if self.unit_var.get() == "C" else item["temp_f"]
        suffix = "\u00b0C" if self.unit_var.get() == "C" else "\u00b0F"
        return f"{round(value)}{suffix}"

    def _minmax_text(self, day):
        unit = self.unit_var.get()
        lo, hi = day.get("temp_min_c"), day.get("temp_max_c")
        if lo is None or hi is None:
            return "--"
        if unit == "F":
            lo, hi = wa.c_to_f(lo), wa.c_to_f(hi)
        return f"{round(hi)}\u00b0 / {round(lo)}\u00b0"

    def _get_icon(self, code, size):
        """Download and cache a weather icon; return None on any failure."""
        if not code or requests is None or ImageTk is None:
            return None
        key = f"{code}|{size[0]}x{size[1]}"
        if key in self._icon_cache:
            return self._icon_cache[key]
        try:
            resp = requests.get(wa.ICON_URL.format(code), timeout=wa.DEFAULT_TIMEOUT)
            resp.raise_for_status()
            img = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize(size)
            photo = ImageTk.PhotoImage(img)
            self._icon_cache[key] = photo
            return photo
        except Exception:
            return None  # icons are optional; never surface a crash

    def _render(self):
        cur = self._current
        if cur:
            self.current_temp.configure(text=self._temp_text(cur))
            location = cur.get("name") or "Current location"
            if cur.get("country"):
                location += f", {cur['country']}"
            self.current_desc.configure(text=f"{cur.get('description', '')}  \u00b7  {location}")
            feels = (cur.get("feels_c") if self.unit_var.get() == "C"
                     else cur.get("feels_f"))
            feels_txt = f"{round(feels)}\u00b0" if feels is not None else "--"
            self.current_details.configure(
                text=(f"Feels like: {feels_txt}\n"
                      f"Humidity: {cur.get('humidity', '--')}%\n"
                      f"Wind: {cur.get('wind_ms', '--')} m/s")
            )
            icon = self._get_icon(cur.get("icon"), (96, 96))
            self.current_icon.configure(image=icon or "")
            self.current_icon.image = icon

        # Hourly row.
        for child in self.hourly_frame.winfo_children():
            child.destroy()
        if self._hourly:
            for col, item in enumerate(self._hourly):
                cell = tk.Frame(self.hourly_frame, bg="white", bd=1, relief="solid")
                cell.grid(row=0, column=col, padx=4, sticky="nsew")
                self.hourly_frame.columnconfigure(col, weight=1)
                tk.Label(cell, text=self._fmt_time(item.get("dt")), bg="white",
                         font=("Segoe UI", 9, "bold")).pack(padx=10, pady=(6, 0))
                icon = self._get_icon(item.get("icon"), (48, 48))
                lbl = tk.Label(cell, bg="white", image=icon or "")
                lbl.image = icon
                lbl.pack()
                tk.Label(cell, text=self._temp_text(item), bg="white").pack(pady=(0, 6))
        else:
            tk.Label(self.hourly_frame, text="No forecast loaded.",
                     bg="#f4f6f8", fg="#888").pack(anchor="w")

        # Daily row.
        for child in self.daily_frame.winfo_children():
            child.destroy()
        if self._daily:
            for col, day in enumerate(self._daily):
                cell = tk.Frame(self.daily_frame, bg="white", bd=1, relief="solid")
                cell.grid(row=0, column=col, padx=4, sticky="nsew")
                self.daily_frame.columnconfigure(col, weight=1)
                tk.Label(cell, text=self._fmt_date(day.get("date")), bg="white",
                         font=("Segoe UI", 9, "bold")).pack(padx=8, pady=(6, 0))
                icon = self._get_icon(day.get("icon"), (48, 48))
                lbl = tk.Label(cell, bg="white", image=icon or "")
                lbl.image = icon
                lbl.pack()
                tk.Label(cell, text=self._minmax_text(day), bg="white").pack()
                tk.Label(cell, text=day.get("description", ""), bg="white",
                         fg="#555", font=("Segoe UI", 8), wraplength=96).pack(pady=(0, 6))
        else:
            tk.Label(self.daily_frame, text="No outlook loaded.",
                     bg="#f4f6f8", fg="#888").pack(anchor="w")

    @staticmethod
    def _fmt_time(dt):
        if not dt:
            return "--"
        return datetime.fromtimestamp(dt, tz=timezone.utc).strftime("%a %H:%M")

    @staticmethod
    def _fmt_date(date_iso):
        if not date_iso:
            return "--"
        try:
            return datetime.strptime(date_iso, "%Y-%m-%d").strftime("%a %d %b")
        except ValueError:
            return date_iso


def main():
    WeatherApp().mainloop()


if __name__ == "__main__":
    main()
