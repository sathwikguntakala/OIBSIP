# Python Task 3 — Advanced Password Generator

**Author: Sathwik Guntakala**

A desktop application that generates strong, random passwords using Python's
cryptographic `secrets` module. It has a tkinter GUI with a live strength meter,
automatic clipboard copy, an option to exclude look-alike characters, and a
session-only history of recent passwords.

## What it does

You choose a length and which character types to include, click **Generate
Password**, and the app produces a random password that always contains at least
one character from every selected type. The password is shown, scored
Weak / Medium / Strong, and copied to your clipboard automatically. The last
five passwords from the current session are listed for convenience — they are
kept in memory only and are never written to disk.

## Features

### Beginner
- Password length with a minimum of **8** enforced.
- Choose character types — uppercase, lowercase, numbers, symbols — with at
  least **2** required.
- Generates and displays a password matching the chosen criteria.
- Input validation: rejects invalid lengths and fewer than two selected types.
- Generate again as many times as you like without restarting.

### Advanced
- GUI with a **length spinbox and slider** (kept in sync) and **checkboxes** for
  each character type.
- Uses the **`secrets`** module (not `random`) for cryptographic randomness.
- **Strength indicator** bar and label (Weak / Medium / Strong), computed from
  length and character diversity.
- **Guarantees at least one character** from each selected type.
- **Copy to Clipboard** button plus **automatic copy on generation**, using
  `pyperclip` with a graceful fallback and error handling if no clipboard is
  available.
- Checkbox to **exclude ambiguous characters** (`0 O l 1 I`).
- Shows the **last 5 generated passwords** for the session only; they are
  **never written to a file**.
- Generation and strength logic live in a separate module
  (`password_logic.py`) so they can be unit tested.

## Project structure

```
Python-Task3-PasswordGenerator/
├── password_generator.py    # tkinter GUI
├── password_logic.py        # generation + strength logic (no GUI)
├── test_password_logic.py   # unit tests for the logic
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── .gitignore
└── screenshots/             # UI screenshots
```

## Requirements

- Python 3.8+
- [`pyperclip`](https://pypi.org/project/pyperclip/)
- `tkinter` (bundled with most Python installs; on some Linux distros install it
  separately, e.g. `sudo apt install python3-tk`)

> On Linux, `pyperclip` needs a clipboard utility such as `xclip` or `xsel`. If
> none is present the app falls back to Tk's own clipboard and, failing that,
> tells you to copy manually — it will not crash.

Install dependencies:

```bash
pip install -r requirements.txt
```

## How to run

From inside the `Python-Task3-PasswordGenerator/` folder:

```bash
python password_generator.py
```

Then set the length, tick at least two character types, and click **Generate
Password**.

## Running the tests

The non-GUI logic has unit tests:

```bash
python -m unittest -v
```

## Screenshots

**Main window** — options, generated password, strength meter and session history:

![Main window](screenshots/main_window.png)

**Strong password** — a long, diverse password scored Strong:

![Strong password](screenshots/strong.png)

**Validation** — fewer than two character types is rejected:

![Validation](screenshots/validation.png)
