# Python Task 5 — Chat Application

**Author: Sathwik Guntakala**

A real-time chat application: a threaded TCP **server** and a **tkinter GUI
client**, with user accounts, multiple rooms, persistent message history and
emoji shortcodes. All messages travel as line-delimited JSON over a small, shared
protocol module.

## What it does

Run the server, then connect one or more clients. Each user registers (password
hashed, never stored in plain text), logs in, and creates or joins named rooms.
Messages appear in real time with timestamps like `[14:35] Alice: Hello`, room
history loads when you join, and the window alerts you when a message arrives
while it isn't focused.

## Features

### Beginner
- A **server** that accepts client connections and a **client** that connects.
- Real-time **two-way messaging** with timestamps (`[14:35] Alice: Hello`).
- Others are **notified when a client disconnects**.
- Works on **localhost**.

### Advanced
- **tkinter GUI** chat window (rooms sidebar, transcript, message box).
- **Registration and login** — usernames and passwords in SQLite, passwords
  hashed with **`hashlib.scrypt`** and a per-user salt (never plain text).
- **Multiple named rooms** — create or join.
- **Message history** loaded when you join a room.
- **In-app notification** (bell + title flash) when the window isn't focused.
- **Emoji shortcodes** such as `:smile:` rendered as Unicode.
- A simple **line-based JSON protocol** in its own module (`protocol.py`).

## Architecture

- `protocol.py` — the wire format (encode/decode + a `MessageBuffer` that
  reassembles lines from TCP chunks). Shared by server and client.
- `database.py` — SQLite users/rooms/messages, scrypt password hashing, history.
- `emoji_shortcodes.py` — shortcode → Unicode rendering.
- `server.py` — threaded socket server (one thread per client).
- `client.py` — tkinter GUI client (networking on a background thread, GUI
  updates marshalled through a queue).
- `test_chat.py` — unit tests for the protocol, auth, history and emoji logic.

## Project structure

```
Python-Task5-ChatApplication/
├── server.py             # threaded TCP server
├── client.py             # tkinter GUI client
├── protocol.py           # line-based JSON protocol
├── database.py           # SQLite: users (scrypt), rooms, history
├── emoji_shortcodes.py   # :smile: -> Unicode
├── test_chat.py          # unit tests (protocol, auth, history, emoji)
├── requirements.txt
├── .gitignore
├── README.md
└── screenshots/
```

## Requirements

Standard library only (`socket`, `threading`, `sqlite3`, `tkinter`, `hashlib`,
`json`). `tkinter` ships with most Python installs; on some Linux distros install
it with `sudo apt install python3-tk`.

## How to run

Start the server:

```bash
python server.py --host 127.0.0.1 --port 5050
```

Then start one or more clients (each in its own terminal):

```bash
python client.py --host 127.0.0.1 --port 5050
```

In each client: enter a username/password, click **Register**, then **Login**.
Type a room name and click **Create / Join** (double-click a room in the list to
join it), then chat. Try emoji shortcodes like `:smile:`, `:wave:`, `:fire:`.

## Running the tests

```bash
python -m unittest -v
```

The tests cover the protocol (including partial-chunk reassembly), password
hashing/verification, registration/login, room history and emoji rendering. They
use no sockets and no GUI.

## Security transparency

Please understand the security model before using this on anything but a trusted
local network:

- **Passwords are hashed, not stored in plain text.** Each password is hashed
  with `hashlib.scrypt` using a random per-user salt, and verified with a
  constant-time comparison. The database never contains the raw password.
- **Message contents are stored in plain text on the server.** Chat messages are
  saved unencrypted in the server's SQLite database (`chat.db`) so history can be
  replayed. Anyone with access to that file can read past messages.
- **Traffic is NOT encrypted.** The client and server communicate over **plain
  TCP** with no TLS. Anyone able to observe the network between client and server
  can read messages and the credentials sent at login. For real use you would put
  this behind TLS (e.g. wrap the sockets with `ssl`) or an encrypted tunnel.
- **There is no end-to-end encryption.** The server can read every message; this
  is a classic client–server design, not an E2E-encrypted one.
- **Scope.** This project is intended for learning and for use on localhost / a
  trusted LAN, not over the public internet as-is.

## Screenshots

**Login** — register or log in, choose the server:

![Login](screenshots/login.png)

**Chat room** — real conversation between two users: timestamps, loaded history,
emoji shortcodes rendered, and the rooms sidebar:

![Chat](screenshots/chat.png)
