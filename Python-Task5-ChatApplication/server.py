"""
Threaded chat server (socket + threading + sqlite3).

Each connected client is handled on its own thread. Clients must register or log
in before joining a room and sending messages. Messages are persisted so history
can be replayed on join, and room members are notified on join/leave.

The wire format is the line-based JSON protocol in :mod:`protocol`.

Run:
    python server.py [--host 127.0.0.1] [--port 5050] [--db chat.db]

NOTE: traffic is plain TCP — it is not encrypted. See the README.

Author: Sathwik Guntakala
"""

import argparse
import socket
import threading

import protocol
from database import Database, AuthError

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5050


class ClientHandler:
    """Per-connection state and message loop."""

    def __init__(self, server, conn, addr):
        self.server = server
        self.conn = conn
        self.addr = addr
        self.buffer = protocol.MessageBuffer()
        self.username = None
        self.room = None

    # -- low-level send ----------------------------------------------------- #

    def send(self, message):
        try:
            self.conn.sendall(protocol.encode(message))
        except OSError:
            pass

    def error(self, detail):
        self.send({"type": protocol.ERROR, "detail": detail})

    # -- main loop ---------------------------------------------------------- #

    def run(self):
        try:
            while True:
                data = self.conn.recv(4096)
                if not data:
                    break
                try:
                    messages = self.buffer.feed(data)
                except protocol.ProtocolError:
                    self.error("Malformed message.")
                    continue
                for message in messages:
                    self.handle(message)
        except OSError:
            pass
        finally:
            self.server.remove_client(self)
            try:
                self.conn.close()
            except OSError:
                pass

    def handle(self, message):
        mtype = message.get("type")
        if mtype == protocol.REGISTER:
            self._register(message)
        elif mtype == protocol.LOGIN:
            self._login(message)
        elif self.username is None:
            self.error("Please register or log in first.")
        elif mtype == protocol.LIST_ROOMS:
            self.send({"type": protocol.ROOMS, "rooms": self.server.db.list_rooms()})
        elif mtype == protocol.CREATE_ROOM:
            self._create_room(message)
        elif mtype == protocol.JOIN:
            self._join(message)
        elif mtype == protocol.MESSAGE:
            self._message(message)
        else:
            self.error(f"Unknown message type: {mtype!r}")

    # -- handlers ----------------------------------------------------------- #

    def _register(self, message):
        try:
            self.server.db.register_user(message.get("username"),
                                         message.get("password"))
        except AuthError as exc:
            self.error(str(exc))
            return
        self.send({"type": protocol.OK, "detail": "Registered. You can log in now."})

    def _login(self, message):
        username = (message.get("username") or "").strip()
        if self.server.db.verify_user(username, message.get("password") or ""):
            self.username = username
            self.send({"type": protocol.OK, "detail": f"Welcome, {username}!"})
            self.send({"type": protocol.ROOMS, "rooms": self.server.db.list_rooms()})
        else:
            self.error("Invalid username or password.")

    def _create_room(self, message):
        try:
            name = self.server.db.ensure_room(message.get("room"))
        except AuthError as exc:
            self.error(str(exc))
            return
        self.send({"type": protocol.OK, "detail": f"Room '{name}' is ready."})
        self.send({"type": protocol.ROOMS, "rooms": self.server.db.list_rooms()})

    def _join(self, message):
        room = (message.get("room") or "").strip()
        if not room:
            self.error("Room name cannot be empty.")
            return
        self.server.db.ensure_room(room)
        previous = self.room
        self.room = room
        if previous and previous != room:
            self.server.broadcast(previous, {
                "type": protocol.USER_LEFT, "room": previous, "username": self.username,
            }, exclude=self)

        # Send history, then announce arrival to others.
        self.send({"type": protocol.HISTORY, "room": room,
                   "messages": self.server.db.get_history(room)})
        self.server.broadcast(room, {
            "type": protocol.USER_JOINED, "room": room, "username": self.username,
        }, exclude=self)
        self.send({"type": protocol.SYSTEM, "text": f"You joined '{room}'."})

    def _message(self, message):
        if not self.room:
            self.error("Join a room before sending messages.")
            return
        text = (message.get("text") or "").strip()
        if not text:
            return
        ts = self.server.db.save_message(self.room, self.username, text)
        self.server.broadcast(self.room, {
            "type": protocol.CHAT, "room": self.room,
            "username": self.username, "text": text, "ts": ts,
        })


class ChatServer:

    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT, db_path="chat.db"):
        self.host = host
        self.port = port
        self.db = Database(db_path)
        self._clients = []
        self._lock = threading.Lock()
        self._sock = None

    def broadcast(self, room, message, exclude=None):
        payload = protocol.encode(message)
        with self._lock:
            targets = [c for c in self._clients if c.room == room and c is not exclude]
        for client in targets:
            try:
                client.conn.sendall(payload)
            except OSError:
                pass

    def remove_client(self, client):
        with self._lock:
            if client in self._clients:
                self._clients.remove(client)
        if client.username and client.room:
            self.broadcast(client.room, {
                "type": protocol.USER_LEFT, "room": client.room,
                "username": client.username,
            }, exclude=client)

    def serve_forever(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen()
        print(f"Chat server listening on {self.host}:{self.port} (plain TCP)")
        try:
            while True:
                conn, addr = self._sock.accept()
                handler = ClientHandler(self, conn, addr)
                with self._lock:
                    self._clients.append(handler)
                threading.Thread(target=handler.run, daemon=True).start()
        except (KeyboardInterrupt, OSError):
            pass
        finally:
            self.shutdown()

    def shutdown(self):
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
        self.db.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chat server")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--db", default="chat.db")
    args = parser.parse_args(argv)
    ChatServer(args.host, args.port, args.db).serve_forever()


if __name__ == "__main__":
    main()
