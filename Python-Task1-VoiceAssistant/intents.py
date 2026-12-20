"""
Intent parsing for the voice assistant.

This module turns a free-form sentence into an ``(intent, slots)`` result using
lightweight regular-expression matching (no exact-keyword requirement and no
heavy NLP dependency). It is pure and has no I/O, so it is easy to unit test.

Custom commands loaded from ``commands.json`` are matched first, so users can
extend or override behaviour.

Author: Sathwik Guntakala
"""

import re

GREETING_WORDS = r"\b(hello|hi|hey|good morning|good evening|howdy)\b"


def _clean(text):
    return (text or "").strip()


def parse_intent(text, custom_commands=None):
    """Classify ``text`` into an intent and extract any slots.

    Returns a dict ``{"intent": str, "slots": dict}``. Known intents:
    ``greet``, ``time``, ``date``, ``search``, ``email``, ``reminder``,
    ``weather``, ``knowledge``, ``custom``, ``exit`` and ``unknown``.
    """
    raw = _clean(text)
    t = raw.lower()
    if not t:
        return {"intent": "unknown", "slots": {}}

    # 1. Custom commands (user-defined) win, so they can override built-ins.
    for phrase, response in (custom_commands or {}).items():
        if phrase and phrase.lower() in t:
            return {"intent": "custom",
                    "slots": {"phrase": phrase, "response": response}}

    # 2. Exit / quit.
    if re.search(r"\b(exit|quit|goodbye|bye|stop listening)\b", t):
        return {"intent": "exit", "slots": {}}

    # 3. Email (before search/knowledge because it is specific).
    if re.search(r"\b(e-?mail|send (?:a|an) mail)\b", t):
        return {"intent": "email", "slots": _email_slots(raw)}

    # 4. Reminder.
    if re.search(r"\b(remind|reminder|alarm)\b", t):
        return {"intent": "reminder", "slots": {"text": raw}}

    # 5. Weather.
    weather = re.search(r"\bweather\b(?:.*?\b(?:in|for|at)\s+(?P<city>[a-z .'-]+))?", t)
    if weather:
        city = (weather.group("city") or "").strip(" .")
        return {"intent": "weather", "slots": {"city": city}}

    # 6. Web search.
    search = re.search(
        r"\b(?:search(?:\s+for)?|google|look up|find)\b\s+(?P<q>.+)", t
    )
    if search:
        query = raw[search.start("q"):].strip()
        query = re.sub(r"\s+(?:on|in)\s+(?:the\s+)?(?:web|internet|google)\s*$",
                       "", query, flags=re.IGNORECASE).strip()
        return {"intent": "search", "slots": {"query": query}}

    # 7. Time / date.
    if re.search(r"\btime\b", t):
        return {"intent": "time", "slots": {}}
    if re.search(r"\b(date|day|today)\b", t):
        return {"intent": "date", "slots": {}}

    # 8. Greeting.
    if re.search(GREETING_WORDS, t):
        return {"intent": "greet", "slots": {}}

    # 9. General-knowledge question.
    if re.search(r"\b(who|what|when|where|why|how|tell me about|define)\b", t):
        return {"intent": "knowledge", "slots": {"question": raw}}

    return {"intent": "unknown", "slots": {}}


def _email_slots(raw):
    """Best-effort extraction of recipient, subject and body from a sentence."""
    slots = {"to": None, "subject": None, "body": None}

    to = re.search(r"\bto\s+([^\s,]+@[^\s,]+)", raw, flags=re.IGNORECASE)
    if to:
        slots["to"] = to.group(1)

    subject = re.search(
        r"\bsubject\s+(.+?)(?:\s+(?:saying|message|body|and)\b|$)",
        raw, flags=re.IGNORECASE,
    )
    if subject:
        slots["subject"] = subject.group(1).strip()

    body = re.search(r"\b(?:saying|message|body)\s+(.+)$", raw, flags=re.IGNORECASE)
    if body:
        slots["body"] = body.group(1).strip()

    return slots
