"""
Advanced Password Generator (GUI)
=================================

A tkinter desktop app that builds cryptographically strong passwords with the
:mod:`secrets` module. It offers a length spinbox, character-type checkboxes, an
option to exclude ambiguous characters, a Weak/Medium/Strong strength meter,
automatic copy-to-clipboard via pyperclip, and a session-only view of the last
five generated passwords (never written to disk).

All generation and scoring lives in :mod:`password_logic` so it can be unit
tested independently of this GUI.

Author: Sathwik Guntakala
"""

import tkinter as tk
from tkinter import ttk, messagebox

import password_logic as pl

try:
    import pyperclip
except ImportError:  # pragma: no cover - handled gracefully at runtime
    pyperclip = None


STRENGTH_COLOURS = {
    "Weak": "#c0392b",      # red
    "Medium": "#f39c12",    # orange
    "Strong": "#27ae60",    # green
}

HISTORY_SIZE = 5
MAX_LENGTH = 64


class PasswordGeneratorApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Advanced Password Generator")
        self.geometry("520x560")
        self.minsize(500, 540)
        self.configure(padx=18, pady=18)

        # Session-only history of generated passwords (kept in memory only).
        self._history = []

        self._build_widgets()

    # -- layout ------------------------------------------------------------- #

    def _build_widgets(self):
        ttk.Label(
            self, text="Advanced Password Generator",
            font=("Segoe UI", 16, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 14))

        # Length (spinbox, minimum enforced by the widget and the logic).
        ttk.Label(self, text="Length:").grid(row=1, column=0, sticky="w", pady=4)
        self.length_var = tk.IntVar(value=16)
        self.length_spin = ttk.Spinbox(
            self, from_=pl.MIN_LENGTH, to=MAX_LENGTH, textvariable=self.length_var,
            width=6,
        )
        self.length_spin.grid(row=1, column=1, sticky="w", pady=4)
        # A slider kept in sync with the spinbox for convenience.
        self.length_scale = ttk.Scale(
            self, from_=pl.MIN_LENGTH, to=MAX_LENGTH, orient="horizontal",
            command=self._on_scale,
        )
        self.length_scale.set(16)
        self.length_scale.grid(row=1, column=2, sticky="we", pady=4, padx=(8, 0))

        # Character-type checkboxes.
        self.use_upper = tk.BooleanVar(value=True)
        self.use_lower = tk.BooleanVar(value=True)
        self.use_digits = tk.BooleanVar(value=True)
        self.use_symbols = tk.BooleanVar(value=True)
        self.exclude_ambiguous = tk.BooleanVar(value=False)

        types_frame = ttk.LabelFrame(self, text="Character types (choose at least 2)")
        types_frame.grid(row=2, column=0, columnspan=3, sticky="we", pady=(12, 8))
        ttk.Checkbutton(types_frame, text="Uppercase (A-Z)",
                        variable=self.use_upper).grid(row=0, column=0, sticky="w", padx=8, pady=3)
        ttk.Checkbutton(types_frame, text="Lowercase (a-z)",
                        variable=self.use_lower).grid(row=0, column=1, sticky="w", padx=8, pady=3)
        ttk.Checkbutton(types_frame, text="Numbers (0-9)",
                        variable=self.use_digits).grid(row=1, column=0, sticky="w", padx=8, pady=3)
        ttk.Checkbutton(types_frame, text="Symbols (!@#...)",
                        variable=self.use_symbols).grid(row=1, column=1, sticky="w", padx=8, pady=3)

        ttk.Checkbutton(
            self, text="Exclude ambiguous characters (0 O l 1 I)",
            variable=self.exclude_ambiguous,
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(0, 10))

        # Generate button.
        ttk.Button(self, text="Generate Password", command=self.on_generate).grid(
            row=4, column=0, columnspan=3, sticky="we", pady=(4, 12)
        )

        # Result display (read-only entry so it can be selected/copied).
        self.password_var = tk.StringVar()
        result = ttk.Entry(self, textvariable=self.password_var,
                           font=("Consolas", 13), justify="center")
        result.grid(row=5, column=0, columnspan=3, sticky="we", ipady=6)
        result.configure(state="readonly")

        ttk.Button(self, text="Copy to Clipboard", command=self.on_copy).grid(
            row=6, column=0, columnspan=3, sticky="we", pady=(8, 4)
        )

        # Status line (clipboard feedback etc.).
        self.status_var = tk.StringVar(value="")
        self.status_label = tk.Label(self, textvariable=self.status_var,
                                     fg="#7f8c8d", anchor="w")
        self.status_label.grid(row=7, column=0, columnspan=3, sticky="we")

        # Strength meter.
        strength_frame = ttk.Frame(self)
        strength_frame.grid(row=8, column=0, columnspan=3, sticky="we", pady=(10, 4))
        ttk.Label(strength_frame, text="Strength:").grid(row=0, column=0, sticky="w")
        self.strength_var = tk.StringVar(value="\u2014")
        self.strength_label = tk.Label(strength_frame, textvariable=self.strength_var,
                                       font=("Segoe UI", 10, "bold"))
        self.strength_label.grid(row=0, column=1, sticky="w", padx=(6, 0))

        self.strength_style = ttk.Style(self)
        self.strength_bar = ttk.Progressbar(self, orient="horizontal",
                                            mode="determinate", maximum=100)
        self.strength_bar.grid(row=9, column=0, columnspan=3, sticky="we", pady=(2, 10))

        # History (session only).
        hist_frame = ttk.LabelFrame(self, text="Last 5 passwords (this session only)")
        hist_frame.grid(row=10, column=0, columnspan=3, sticky="nsew")
        self.history_list = tk.Listbox(hist_frame, height=5, font=("Consolas", 10))
        self.history_list.pack(fill="both", expand=True, padx=6, pady=6)

        self.columnconfigure(2, weight=1)
        self.rowconfigure(10, weight=1)

    # -- behaviour ---------------------------------------------------------- #

    def _on_scale(self, value):
        # Keep the spinbox in step with the slider.
        self.length_var.set(int(float(value)))

    def _read_length(self):
        """Return the length as an int, or None if the field is not valid."""
        try:
            return int(self.length_var.get())
        except (tk.TclError, ValueError):
            # Spinbox may contain free-typed text.
            raw = self.length_spin.get().strip()
            try:
                return int(raw)
            except ValueError:
                return None

    def on_generate(self):
        length = self._read_length()
        if length is None:
            messagebox.showwarning("Invalid input", "Length must be a whole number.")
            return

        try:
            password = pl.generate_password(
                length,
                use_upper=self.use_upper.get(),
                use_lower=self.use_lower.get(),
                use_digits=self.use_digits.get(),
                use_symbols=self.use_symbols.get(),
                exclude_ambiguous=self.exclude_ambiguous.get(),
            )
        except pl.PasswordCriteriaError as exc:
            messagebox.showwarning("Invalid criteria", str(exc))
            return

        self.password_var.set(password)
        self._update_strength(password)
        self._add_to_history(password)

        # Automatically copy on generation, handling clipboard errors gracefully.
        self._copy_to_clipboard(password, auto=True)

    def on_copy(self):
        password = self.password_var.get()
        if not password:
            self.status_var.set("Nothing to copy yet \u2014 generate a password first.")
            return
        self._copy_to_clipboard(password, auto=False)

    def _copy_to_clipboard(self, password, auto):
        prefix = "Generated and copied" if auto else "Copied"
        # Try pyperclip first; fall back to Tk's own clipboard; report failure.
        if pyperclip is not None:
            try:
                pyperclip.copy(password)
                self.status_var.set(f"{prefix} to clipboard.")
                return
            except Exception:
                pass  # fall through to the Tk fallback
        try:
            self.clipboard_clear()
            self.clipboard_append(password)
            self.status_var.set(f"{prefix} to clipboard.")
        except Exception:
            msg = "Generated (clipboard unavailable \u2014 copy manually)." if auto \
                else "Clipboard unavailable \u2014 please copy manually."
            self.status_var.set(msg)

    def _update_strength(self, password):
        label, percent = pl.password_strength(password)
        colour = STRENGTH_COLOURS.get(label, "#7f8c8d")
        self.strength_var.set(label)
        self.strength_label.configure(fg=colour)
        self.strength_bar["value"] = percent
        # Colour the progress bar to match the label.
        style_name = f"{label}.Horizontal.TProgressbar"
        self.strength_style.configure(style_name, background=colour)
        self.strength_bar.configure(style=style_name)

    def _add_to_history(self, password):
        # Keep only the most recent HISTORY_SIZE, newest first, in memory only.
        self._history.insert(0, password)
        del self._history[HISTORY_SIZE:]
        self.history_list.delete(0, tk.END)
        for item in self._history:
            self.history_list.insert(tk.END, item)


def main():
    app = PasswordGeneratorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
