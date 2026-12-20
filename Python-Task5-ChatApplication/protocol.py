"""
Line-based JSON wire protocol for the chat application.

Every message is a single JSON object on its own line, terminated by ``\\n``.
This keeps framing trivial: read bytes, split on newlines, parse each line.

Both the server and the client use this module so the wire format lives in
exactly one place. It is pure (no sockets) and unit tested.

Author: Sathwik Guntakala
"""

import json

# Message types (the "type" field of every message).
# Client -> server
REGISTER = "register"
LOGIN = "login"
CREATE_ROOM = "create_room"
JOIN = "join"
LIST_ROOMS = "list_rooms"
MESSAGE = "message"

# Server -> client
OK = "ok"
ERROR = "error"
ROOMS = "rooms"
HISTORY = "history"
CHAT = "chat"            # a chat line delivered to a room
USER_JOINED = "user_joined"
USER_LEFT = "user_left"
SYSTEM = "system"


class ProtocolError(Exception):
    """Raised when a line cannot be parsed as a protocol message."""


def encode(message):
    """Serialise a dict to a single newline-terminated UTF-8 line."""
    if not isinstance(message, dict) or "type" not in message:
        raise ProtocolError("A message must be a dict with a 'type' field.")
    return (json.dumps(message, separators=(",", ":"), ensure_ascii=False)
            + "\n").encode("utf-8")


def decode(line):
    """Parse one line (str or bytes, without the newline) into a dict."""
    if isinstance(line, (bytes, bytearray)):
        line = line.decode("utf-8")
    try:
        obj = json.loads(line)
    except ValueError as exc:
        raise ProtocolError(f"Invalid JSON: {exc}") from exc
    if not isinstance(obj, dict) or "type" not in obj:
        raise ProtocolError("Decoded message is not an object with a 'type'.")
    return obj


class MessageBuffer:
    """Accumulates received bytes and yields complete messages.

    Sockets deliver arbitrary chunks, so a single ``recv`` may contain part of a
    line, several lines, or a split multibyte character. ``feed`` buffers bytes
    and returns the list of fully-received messages decoded so far.
    """

    def __init__(self):
        self._buffer = bytearray()

    def feed(self, data):
        """Add received bytes; return a list of decoded messages (maybe empty)."""
        self._buffer.extend(data)
        messages = []
        while b"\n" in self._buffer:
            line, _, rest = self._buffer.partition(b"\n")
            self._buffer = bytearray(rest)
            if line.strip():  # ignore blank keep-alive lines
                messages.append(decode(bytes(line)))
        return messages
