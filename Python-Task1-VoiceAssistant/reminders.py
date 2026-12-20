"""
Reminder parsing and scheduling.

``parse_reminder`` extracts a duration and a message from a free-form sentence.
``ReminderManager`` schedules an audible callback after that duration. The timer
factory is injectable so the scheduling logic can be unit tested without waiting
in real time.

Author: Sathwik Guntakala
"""

import re
import threading

UNIT_SECONDS = {
    "second": 1, "seconds": 1, "sec": 1, "secs": 1,
    "minute": 60, "minutes": 60, "min": 60, "mins": 60,
    "hour": 3600, "hours": 3600, "hr": 3600, "hrs": 3600,
}

_DURATION_RE = re.compile(
    r"(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)", re.IGNORECASE
)


class ReminderError(ValueError):
    """Raised when a reminder request cannot be understood."""


def parse_duration(text):
    """Return the total duration in seconds found in ``text`` (0 if none)."""
    total = 0
    for value, unit in _DURATION_RE.findall(text or ""):
        total += int(value) * UNIT_SECONDS[unit.lower()]
    return total


def parse_reminder(text):
    """Parse ``text`` into ``(seconds, message)``.

    Examples that work:
        "remind me in 5 minutes to drink water"
        "set a reminder for 30 seconds to stretch"
    Raises :class:`ReminderError` if no duration is present.
    """
    seconds = parse_duration(text)
    if seconds <= 0:
        raise ReminderError(
            "I could not find a duration. Try 'remind me in 5 minutes to ...'."
        )

    # The message is whatever follows "to ...", else text after the duration.
    message = None
    to_match = re.search(r"\bto\s+(.+)$", text, flags=re.IGNORECASE)
    if to_match:
        message = to_match.group(1).strip()
        # Drop a trailing duration clause if the sentence ended with it.
        message = re.sub(
            r"\s+in\s+\d+\s*(?:seconds?|secs?|minutes?|mins?|hours?|hrs?)\s*$",
            "", message, flags=re.IGNORECASE,
        ).strip()

    if not message:
        message = "Reminder!"
    return seconds, message


class ReminderManager:
    """Schedules reminder callbacks after a delay.

    ``timer_factory(seconds, callback)`` must return an object with ``start``
    and ``cancel`` methods. It defaults to :class:`threading.Timer`; tests can
    pass a fake that fires immediately.
    """

    def __init__(self, timer_factory=None):
        self._timer_factory = timer_factory or threading.Timer
        self._timers = []

    def schedule(self, seconds, message, on_fire):
        """Schedule ``on_fire(message)`` after ``seconds`` seconds."""
        timer = self._timer_factory(seconds, lambda: on_fire(message))
        self._timers.append(timer)
        timer.start()
        return timer

    def cancel_all(self):
        for timer in self._timers:
            try:
                timer.cancel()
            except Exception:
                pass
        self._timers.clear()

    @property
    def active_count(self):
        return len(self._timers)
