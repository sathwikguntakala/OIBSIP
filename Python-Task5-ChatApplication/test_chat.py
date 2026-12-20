"""
Unit tests for the chat protocol, authentication, history and emoji logic.

No sockets or GUI are involved — only the pure/stateful logic modules.

Run with:
    python -m unittest -v
"""

import os
import tempfile
import unittest

import database
import emoji_shortcodes as emoji
import protocol


class ProtocolTests(unittest.TestCase):

    def test_round_trip(self):
        msg = {"type": protocol.CHAT, "room": "general", "username": "alice",
               "text": "hello", "ts": 1700000000}
        self.assertEqual(protocol.decode(protocol.encode(msg)[:-1]), msg)

    def test_encode_requires_type(self):
        with self.assertRaises(protocol.ProtocolError):
            protocol.encode({"no": "type"})

    def test_decode_rejects_bad_json(self):
        with self.assertRaises(protocol.ProtocolError):
            protocol.decode("{not json")

    def test_decode_rejects_non_object(self):
        with self.assertRaises(protocol.ProtocolError):
            protocol.decode("[1, 2, 3]")

    def test_buffer_splits_multiple_lines(self):
        buf = protocol.MessageBuffer()
        data = (protocol.encode({"type": "a"}) + protocol.encode({"type": "b"}))
        msgs = buf.feed(data)
        self.assertEqual([m["type"] for m in msgs], ["a", "b"])

    def test_buffer_handles_partial_chunks(self):
        buf = protocol.MessageBuffer()
        raw = protocol.encode({"type": protocol.CHAT, "text": "hi"})
        self.assertEqual(buf.feed(raw[:5]), [])         # incomplete line
        msgs = buf.feed(raw[5:])                          # completes it
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["text"], "hi")

    def test_buffer_ignores_blank_lines(self):
        buf = protocol.MessageBuffer()
        self.assertEqual(buf.feed(b"\n\n"), [])


class PasswordTests(unittest.TestCase):

    def test_hash_is_not_plaintext(self):
        stored = database.hash_password("secret123")
        self.assertNotIn("secret123", stored)
        self.assertTrue(stored.startswith("scrypt$"))

    def test_verify_roundtrip(self):
        stored = database.hash_password("correct horse")
        self.assertTrue(database.verify_password("correct horse", stored))
        self.assertFalse(database.verify_password("wrong", stored))

    def test_salts_differ(self):
        self.assertNotEqual(database.hash_password("x"),
                            database.hash_password("x"))


class DatabaseTests(unittest.TestCase):

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = database.Database(self.path)

    def tearDown(self):
        self.db.close()
        os.remove(self.path)

    def test_default_room_exists(self):
        self.assertIn("general", self.db.list_rooms())

    def test_register_and_login(self):
        self.db.register_user("alice", "pw")
        self.assertTrue(self.db.verify_user("alice", "pw"))
        self.assertFalse(self.db.verify_user("alice", "nope"))
        self.assertFalse(self.db.verify_user("ghost", "pw"))

    def test_duplicate_registration_rejected(self):
        self.db.register_user("bob", "pw")
        with self.assertRaises(database.AuthError):
            self.db.register_user("bob", "other")

    def test_empty_credentials_rejected(self):
        with self.assertRaises(database.AuthError):
            self.db.register_user("", "pw")
        with self.assertRaises(database.AuthError):
            self.db.register_user("x", "")

    def test_create_and_list_rooms(self):
        self.db.ensure_room("python")
        self.db.ensure_room("python")  # idempotent
        rooms = self.db.list_rooms()
        self.assertIn("python", rooms)
        self.assertEqual(len(rooms), len(set(rooms)))

    def test_history_order_and_limit(self):
        for i in range(5):
            self.db.save_message("general", "alice", f"msg{i}", ts=1700000000 + i)
        history = self.db.get_history("general", limit=3)
        self.assertEqual([m["text"] for m in history], ["msg2", "msg3", "msg4"])
        self.assertEqual(history[0]["username"], "alice")

    def test_history_is_per_room(self):
        self.db.save_message("general", "a", "hi")
        self.db.ensure_room("other")
        self.assertEqual(self.db.get_history("other"), [])


class EmojiTests(unittest.TestCase):

    def test_known_shortcodes(self):
        self.assertEqual(emoji.render("hi :smile:"), "hi \U0001F604")
        self.assertEqual(emoji.render(":+1:"), "\U0001F44D")

    def test_multiple_in_one_string(self):
        out = emoji.render(":wave: hello :fire:")
        self.assertIn("\U0001F44B", out)
        self.assertIn("\U0001F525", out)

    def test_unknown_left_alone(self):
        self.assertEqual(emoji.render("ratio :notacode: 1"), "ratio :notacode: 1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
