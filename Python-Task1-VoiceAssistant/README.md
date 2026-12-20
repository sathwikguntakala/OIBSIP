# Python Task 1 — Voice Assistant

**Author: Sathwik Guntakala**

A Python voice assistant that listens on the microphone, understands free-form
spoken commands, and replies out loud. It can greet you, tell the time and date,
search the web, send email, set timed reminders, report the weather and answer a
few general-knowledge questions. A `--text` mode lets you try everything without
a microphone.

## What it does

Speak (or type, with `--text`) a natural sentence. The assistant classifies your
intent — it does **not** require exact keywords — and acts on it, speaking the
reply with `pyttsx3`. If it can't understand speech, it asks you to repeat.

## Features

### Beginner
- Captures microphone input with `speech_recognition`.
- Responds to "hello" with a greeting.
- Tells the current **time** and **date**.
- **Web search** on a spoken topic (opens the browser with the query).
- Asks you to **repeat** if speech isn't understood.
- Speaks all responses with `pyttsx3`.

### Advanced
- **Free-form intent parsing** (regex-based, not exact-keyword) in `intents.py`.
- **Send email by voice** via `smtplib`, credentials from `.env`
  (**use a dummy/test account**).
- **Timed reminders** with an audible alert after the duration (`reminders.py`).
- **Live weather** via OpenWeatherMap (key from `.env`).
- **General-knowledge answers** from a small local knowledge base
  (`knowledge.py`), falling back to a web search.
- **Custom commands** you can add in `commands.json`.
- `--text` mode for testing without a microphone.

## Architecture

- `assistant.py` — the app: speech in/out, dispatch, email, reminders, weather,
  the two run loops and the CLI.
- `intents.py` — pure intent parsing (unit tested).
- `reminders.py` — duration parsing + scheduling (unit tested).
- `knowledge.py` — local knowledge base lookup.
- `commands.json` — user-defined custom commands.

## Project structure

```
Python-Task1-VoiceAssistant/
├── assistant.py          # main app (voice + --text modes)
├── intents.py            # free-form intent parsing
├── reminders.py          # reminder parsing + scheduling
├── knowledge.py          # local knowledge base
├── commands.json         # custom commands
├── test_intents.py       # unit tests
├── test_reminders.py     # unit tests
├── requirements.txt
├── .env.example          # copy to .env for email + weather
├── .gitignore
├── README.md
└── screenshots/
```

## Setup

```bash
pip install -r requirements.txt
```

Microphone capture also needs **PyAudio** (`pip install pyaudio`; on Linux
install `portaudio19-dev` first). `tkinter` is not required. For email and
weather, copy the template and fill it in:

```bash
cp .env.example .env
# edit .env: EMAIL_ADDRESS / EMAIL_PASSWORD (a TEST account) and OPENWEATHER_API_KEY
```

`.env` is git-ignored and never committed.

## How to run

Voice mode (needs a microphone):

```bash
python assistant.py
```

Text mode (no microphone — great for testing):

```bash
python assistant.py --text
```

Try: `hello`, `what time is it`, `what is the date today`, `what is python`,
`remind me in 5 seconds to stretch`, `search for python tutorials`,
`send an email to test@example.com subject Hi saying hello`,
`what is the weather in London`.

## Running the tests

```bash
python -m unittest -v
```

The tests cover intent parsing and reminder logic and make no network calls.

## Privacy

This assistant processes a few kinds of personal data. Please understand how
before using it:

- **Audio / your voice.** In voice mode, recorded audio is sent over the
  internet to Google's free Web Speech API (via `speech_recognition`'s
  `recognize_google`) to be transcribed. That means your spoken words leave your
  machine and are processed by a third party. Use `--text` mode if you don't want
  audio sent anywhere, or switch to an offline recognizer (e.g. Vosk/CMU Sphinx).
- **Email contents.** When you send email by voice, the recipient, subject and
  body are transmitted to your configured SMTP server using your credentials.
  Credentials are read from `.env` (never hard-coded, never committed) — and you
  should use a **dedicated test account**, not your primary email.
- **Location / city text.** Weather lookups send the city name you provide to
  OpenWeatherMap. No GPS or precise location is used.
- **Local only.** Reminders, custom commands and the knowledge base are handled
  entirely on your machine. Nothing is logged to disk by this app, and no audio
  or transcript is stored.

## Screenshots

**Text mode** — a real `--text` session (reminder alert included):

![Text mode](screenshots/text_mode.png)

> This is a command-line assistant, so the screenshot is a terminal session.
> Voice mode additionally needs a microphone and speakers to test.
