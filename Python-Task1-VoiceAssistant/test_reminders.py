"""Unit tests for reminder duration parsing and scheduling."""

import unittest

import reminders


class DurationTests(unittest.TestCase):

    def test_parse_duration_units(self):
        self.assertEqual(reminders.parse_duration("in 30 seconds"), 30)
        self.assertEqual(reminders.parse_duration("in 5 minutes"), 300)
        self.assertEqual(reminders.parse_duration("in 2 hours"), 7200)

    def test_parse_duration_combined(self):
        self.assertEqual(reminders.parse_duration("1 hour 30 minutes"), 5400)

    def test_parse_duration_none(self):
        self.assertEqual(reminders.parse_duration("remind me to sleep"), 0)


class ReminderParseTests(unittest.TestCase):

    def test_message_and_seconds(self):
        seconds, message = reminders.parse_reminder(
            "remind me in 5 minutes to drink water"
        )
        self.assertEqual(seconds, 300)
        self.assertEqual(message, "drink water")

    def test_duration_after_task(self):
        seconds, message = reminders.parse_reminder(
            "remind me to stretch in 10 seconds"
        )
        self.assertEqual(seconds, 10)
        self.assertEqual(message, "stretch")

    def test_default_message(self):
        seconds, message = reminders.parse_reminder("set an alarm for 15 seconds")
        self.assertEqual(seconds, 15)
        self.assertEqual(message, "Reminder!")

    def test_no_duration_raises(self):
        with self.assertRaises(reminders.ReminderError):
            reminders.parse_reminder("remind me to do something")


class FakeTimer:
    """A stand-in for threading.Timer that fires immediately on start()."""
    def __init__(self, seconds, callback):
        self.seconds = seconds
        self.callback = callback
        self.started = False

    def start(self):
        self.started = True
        self.callback()

    def cancel(self):
        pass


class SchedulingTests(unittest.TestCase):

    def test_schedule_fires_callback_with_message(self):
        fired = []
        mgr = reminders.ReminderManager(timer_factory=FakeTimer)
        mgr.schedule(300, "call mom", lambda msg: fired.append(msg))
        self.assertEqual(fired, ["call mom"])
        self.assertEqual(mgr.active_count, 1)

    def test_cancel_all(self):
        mgr = reminders.ReminderManager(timer_factory=FakeTimer)
        mgr.schedule(10, "x", lambda msg: None)
        mgr.cancel_all()
        self.assertEqual(mgr.active_count, 0)

    def test_real_timer_fires(self):
        # Uses the real threading.Timer with a tiny delay to prove integration.
        import threading
        event = threading.Event()
        mgr = reminders.ReminderManager()
        mgr.schedule(0.05, "ping", lambda msg: event.set())
        self.assertTrue(event.wait(timeout=2.0))
        mgr.cancel_all()


if __name__ == "__main__":
    unittest.main(verbosity=2)
