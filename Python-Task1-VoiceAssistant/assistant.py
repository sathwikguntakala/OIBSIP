"""
Voice Assistant
===============

A desktop voice assistant that listens on the microphone (via
``speech_recognition``), speaks replies (via ``pyttsx3``), and can tell the time
and date, search the web, send email, set timed reminders, report the weather
and answer a few general-knowledge questions. Free-form sentences are classified
by :mod:`intents`; reminders by :mod:`reminders`; knowledge by :mod:`knowledge`.

Run with voice:
    python assistant.py
Run in text mode (no microphone needed, handy for testing):
    python assistant.py --text

Heavy / platform libraries (speech_recognition, pyttsx3) are imported lazily so
text mode and the unit tests work without audio hardware.

Author: Sathwik Guntakala
"""

import argparse
import datetime as dt
import json
import os
import smtplib
import webbrowser
from email.message import EmailMessage

import intents
import knowledge
import reminders

HERE = os.path.dirname(os.path.abspath(__file__))
COMMANDS_PATH = os.path.join(HERE, "commands.json")


def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(HERE, ".env"))
    except ImportError:
        pass


def load_custom_commands(path=COMMANDS_PATH):
    """Load user-defined phrase -> response mappings from commands.json."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return {str(k): str(v) for k, v in data.get("commands", {}).items()}
    except (FileNotFoundError, ValueError, OSError):
        return {}


class VoiceAssistant:

    def __init__(self, text_mode=False, open_browser=True):
        self.text_mode = text_mode
        self.open_browser = open_browser
        self.custom_commands = load_custom_commands()
        self.reminders = reminders.ReminderManager()
        self._tts = self._init_tts()

    # -- speech output ------------------------------------------------------ #

    def _init_tts(self):
        if self.text_mode:
            return None
        try:
            import pyttsx3
            return pyttsx3.init()
        except Exception:
            # No audio backend available; degrade to printing only.
            return None

    def speak(self, text):
        print(f"Assistant: {text}")
        if self._tts is not None:
            try:
                self._tts.say(text)
                self._tts.runAndWait()
            except Exception:
                pass

    # -- speech input ------------------------------------------------------- #

    def listen(self):
        """Capture one utterance from the microphone and return text or None."""
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            print("Listening...")
            audio = recognizer.listen(source)
        try:
            return recognizer.recognize_google(audio)
        except sr.UnknownValueError:
            self.speak("Sorry, I did not catch that. Could you repeat?")
            return None
        except sr.RequestError:
            self.speak("The speech service is unavailable right now.")
            return None

    # -- dispatch ----------------------------------------------------------- #

    def handle(self, text):
        """Route a recognised sentence to the right action; return the reply."""
        result = intents.parse_intent(text, self.custom_commands)
        intent, slots = result["intent"], result["slots"]
        handler = getattr(self, f"_do_{intent}", self._do_unknown)
        reply = handler(slots)
        if reply:
            self.speak(reply)
        return intent

    def _do_custom(self, slots):
        return slots.get("response") or "Okay."

    def _do_greet(self, _slots):
        return "Hello! How can I help you today?"

    def _do_time(self, _slots):
        return f"The time is {dt.datetime.now():%I:%M %p}."

    def _do_date(self, _slots):
        return f"Today is {dt.datetime.now():%A, %B %d, %Y}."

    def _do_search(self, slots):
        query = slots.get("query")
        if not query:
            return "What would you like me to search for?"
        if self.open_browser:
            webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching the web for {query}."

    def _do_weather(self, slots):
        city = slots.get("city")
        if not city:
            return "Which city's weather would you like?"
        key = os.getenv("OPENWEATHER_API_KEY")
        if not key:
            return "No weather API key is configured. Add OPENWEATHER_API_KEY to .env."
        try:
            import requests
            resp = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": key, "units": "metric"},
                timeout=10,
            )
            if resp.status_code != 200:
                return f"I couldn't get the weather for {city}."
            data = resp.json()
            desc = data["weather"][0]["description"]
            temp = data["main"]["temp"]
            return f"It is {temp:.0f} degrees Celsius with {desc} in {city}."
        except Exception:
            return "I had trouble reaching the weather service."

    def _do_knowledge(self, slots):
        found = knowledge.answer(slots.get("question"))
        if found:
            return found
        # Fall back to a web search for anything we don't know.
        return self._do_search({"query": slots.get("question")})

    def _do_reminder(self, slots):
        try:
            seconds, message = reminders.parse_reminder(slots.get("text", ""))
        except reminders.ReminderError as exc:
            return str(exc)
        self.reminders.schedule(seconds, message, self._fire_reminder)
        unit = "second" if seconds == 1 else "seconds"
        return f"Okay, I'll remind you in {seconds} {unit}: {message}"

    def _fire_reminder(self, message):
        self.speak(f"Reminder: {message}")

    def _do_email(self, slots):
        to = slots.get("to")
        if not to:
            return "Who should I send the email to? Please include an address."
        subject = slots.get("subject") or "(no subject)"
        body = slots.get("body") or ""
        ok, detail = self.send_email(to, subject, body)
        return detail

    def send_email(self, to_addr, subject, body):
        """Send an email via SMTP using credentials from the environment."""
        sender = os.getenv("EMAIL_ADDRESS")
        password = os.getenv("EMAIL_PASSWORD")
        host = os.getenv("EMAIL_SMTP_SERVER", "smtp.gmail.com")
        port = int(os.getenv("EMAIL_SMTP_PORT", "587"))
        if not sender or not password:
            return False, ("Email is not configured. Add EMAIL_ADDRESS and "
                           "EMAIL_PASSWORD to .env (use a test account).")
        msg = EmailMessage()
        msg["From"] = sender
        msg["To"] = to_addr
        msg["Subject"] = subject
        msg.set_content(body)
        try:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.starttls()
                server.login(sender, password)
                server.send_message(msg)
            return True, f"Email sent to {to_addr}."
        except Exception as exc:
            return False, f"I couldn't send the email: {exc}"

    def _do_exit(self, _slots):
        return "Goodbye!"

    def _do_unknown(self, _slots):
        return "Sorry, I didn't understand that. Could you say it another way?"

    # -- loops -------------------------------------------------------------- #

    def run_text(self, input_fn=input):
        self.speak("Text mode ready. Type a command, or 'exit' to quit.")
        while True:
            try:
                text = input_fn("You: ")
            except EOFError:
                break
            if text is None:
                break
            intent = self.handle(text)
            if intent == "exit":
                break
        self.reminders.cancel_all()

    def run_voice(self):
        self.speak("Voice mode ready. Say something, or 'exit' to quit.")
        while True:
            text = self.listen()
            if not text:
                continue
            intent = self.handle(text)
            if intent == "exit":
                break
        self.reminders.cancel_all()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Voice assistant")
    parser.add_argument("--text", action="store_true",
                        help="Run in text mode (no microphone required).")
    parser.add_argument("--no-browser", action="store_true",
                        help="Do not actually open a web browser on search.")
    args = parser.parse_args(argv)

    load_env()
    assistant = VoiceAssistant(text_mode=args.text, open_browser=not args.no_browser)
    if args.text:
        assistant.run_text()
    else:
        assistant.run_voice()


if __name__ == "__main__":
    main()
