"""Unit tests for free-form intent parsing and the knowledge base."""

import unittest

import intents
import knowledge


class IntentTests(unittest.TestCase):

    def assertIntent(self, text, expected, custom=None):
        self.assertEqual(intents.parse_intent(text, custom)["intent"], expected)

    def test_greetings(self):
        for text in ("Hello there", "hi", "hey assistant", "Good morning!"):
            self.assertIntent(text, "greet")

    def test_time_and_date(self):
        self.assertIntent("what time is it", "time")
        self.assertIntent("tell me the current time please", "time")
        self.assertIntent("what's the date today", "date")
        self.assertIntent("what day is it", "date")

    def test_search_freeform(self):
        for text in ("search for python tutorials",
                     "google best pizza near me",
                     "look up the speed of light",
                     "find cheap flights to Tokyo"):
            self.assertIntent(text, "search")

    def test_search_query_extraction(self):
        result = intents.parse_intent("search for python decorators on the web")
        self.assertEqual(result["intent"], "search")
        self.assertEqual(result["slots"]["query"], "python decorators")

    def test_weather_and_city(self):
        result = intents.parse_intent("what is the weather in London")
        self.assertEqual(result["intent"], "weather")
        self.assertEqual(result["slots"]["city"], "london")
        self.assertEqual(intents.parse_intent("weather")["intent"], "weather")

    def test_email_slots(self):
        result = intents.parse_intent(
            "send an email to test@example.com subject Hello saying how are you"
        )
        self.assertEqual(result["intent"], "email")
        self.assertEqual(result["slots"]["to"], "test@example.com")
        self.assertEqual(result["slots"]["subject"], "Hello")
        self.assertEqual(result["slots"]["body"], "how are you")

    def test_reminder(self):
        self.assertIntent("remind me in 5 minutes to call mom", "reminder")
        self.assertIntent("set an alarm for 10 seconds", "reminder")

    def test_knowledge_question(self):
        self.assertIntent("what is python", "knowledge")
        self.assertIntent("tell me about smtp", "knowledge")

    def test_custom_command_overrides(self):
        custom = {"tell me a joke": "ha ha"}
        result = intents.parse_intent("please tell me a joke now", custom)
        self.assertEqual(result["intent"], "custom")
        self.assertEqual(result["slots"]["response"], "ha ha")

    def test_exit(self):
        self.assertIntent("exit", "exit")
        self.assertIntent("goodbye assistant", "exit")

    def test_unknown_and_empty(self):
        self.assertIntent("", "unknown")
        self.assertIntent("asdfghjkl zxcv", "unknown")


class KnowledgeTests(unittest.TestCase):

    def test_direct_phrase(self):
        self.assertIn("programming language", knowledge.answer("what is python"))

    def test_keyword_match(self):
        self.assertIsNotNone(knowledge.answer("tell me about SMTP email"))

    def test_unknown_returns_none(self):
        self.assertIsNone(knowledge.answer("what is the airspeed of a swallow"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
