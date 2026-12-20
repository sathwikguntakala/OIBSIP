"""
Chat client (tkinter GUI).

Connects to the chat server, lets the user register / log in, create or join
named rooms, and exchange messages in real time. Messages show a timestamp like
``[14:35] alice: hello``, emoji shortcodes such as ``:smile:`` render as Unicode,
and the window alerts (bell + title flash) when a message arrives while it is not
focused.

Networking runs on a background thread; decoded messages are handed to the Tk
thread through a queue drained on a timer, which keeps all widget access on the
main thread.

Run:
    python client.py [--host 127.0.0.1] [--port 5050]

NOTE: traffic is plain TCP and is not encrypted. See the README.

Author: Sathwik Guntakala
"""

import argparse
import queue
import socket
import threading
import time
import tkinter as tk
from tkinter import ttk

import emoji_shortcodes as emoji
import protocol

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5050


class ChatClient(tk.Tk):

    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT):
        super().__init__()
        self.title("Chat")
        self.geometry("640x560")
        self.configure(bg="#eceff4")

        self.host_var = tk.StringVar(value=host)
        self.port_var = tk.StringVar(value=str(port))
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.room_var = tk.StringVar()
        self.message_var = tk.StringVar()

        self._sock = None
        self._buffer = protocol.MessageBuffer()
        self._queue = queue.Queue()
        self._pending_login = False
        self._focused = True
        self.username = None
        self.room = None

        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_login()
        self.after(100, self._drain_queue)

    # -- screens ------------------------------------------------------------ #

    def _build_login(self):
        self.login_frame = tk.Frame(self, bg="#eceff4", padx=24, pady=24)
        self.login_frame.pack(fill="both", expand=True)

        tk.Label(self.login_frame, text="Chat Login", bg="#eceff4",
                 font=("Segoe UI", 18, "bold")).grid(row=0, column=0, columnspan=2,
                                                     pady=(0, 16), sticky="w")

        rows = [("Server:", self.host_var), ("Port:", self.port_var),
                ("Username:", self.username_var)]
        for i, (label, var) in enumerate(rows, start=1):
            tk.Label(self.login_frame, text=label, bg="#eceff4").grid(
                row=i, column=0, sticky="e", padx=6, pady=4)
            ttk.Entry(self.login_frame, textvariable=var, width=26).grid(
                row=i, column=1, sticky="w", pady=4)

        tk.Label(self.login_frame, text="Password:", bg="#eceff4").grid(
            row=4, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(self.login_frame, textvariable=self.password_var, width=26,
                  show="*").grid(row=4, column=1, sticky="w", pady=4)

        btns = tk.Frame(self.login_frame, bg="#eceff4")
        btns.grid(row=5, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="Register", command=self.do_register).pack(side="left", padx=6)
        ttk.Button(btns, text="Login", command=self.do_login).pack(side="left", padx=6)

        self.login_status = tk.Label(self.login_frame, text="", bg="#eceff4",
                                     fg="#bf616a", wraplength=320, justify="left")
        self.login_status.grid(row=6, column=0, columnspan=2, sticky="w")

    def _build_chat(self):
        self.login_frame.pack_forget()
        self.chat_frame = tk.Frame(self, bg="#eceff4")
        self.chat_frame.pack(fill="both", expand=True)

        header = tk.Frame(self.chat_frame, bg="#eceff4", padx=10, pady=6)
        header.pack(fill="x")
        self.header_label = tk.Label(header, bg="#eceff4", font=("Segoe UI", 11, "bold"),
                                     text=f"{self.username} \u2014 no room")
        self.header_label.pack(side="left")

        body = tk.Frame(self.chat_frame, bg="#eceff4")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Rooms sidebar.
        side = tk.Frame(body, bg="#eceff4")
        side.pack(side="left", fill="y", padx=(0, 10))
        tk.Label(side, text="Rooms", bg="#eceff4", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.rooms_list = tk.Listbox(side, width=16, height=14)
        self.rooms_list.pack(fill="y", expand=True)
        self.rooms_list.bind("<Double-Button-1>", lambda _e: self._join_selected())
        entry = ttk.Entry(side, textvariable=self.room_var, width=16)
        entry.pack(pady=(6, 2))
        ttk.Button(side, text="Create / Join",
                   command=lambda: self.join_room(self.room_var.get())).pack(fill="x")

        # Chat transcript + input.
        main = tk.Frame(body, bg="#eceff4")
        main.pack(side="left", fill="both", expand=True)
        self.chat_text = tk.Text(main, state="disabled", wrap="word",
                                 font=("Segoe UI", 10), bg="white")
        self.chat_text.pack(fill="both", expand=True)
        self.chat_text.tag_configure("system", foreground="#888")
        self.chat_text.tag_configure("me", foreground="#2e7d32")

        input_row = tk.Frame(main, bg="#eceff4")
        input_row.pack(fill="x", pady=(6, 0))
        msg_entry = ttk.Entry(input_row, textvariable=self.message_var)
        msg_entry.pack(side="left", fill="x", expand=True)
        msg_entry.bind("<Return>", lambda _e: self.send_message(self.message_var.get()))
        ttk.Button(input_row, text="Send",
                   command=lambda: self.send_message(self.message_var.get())).pack(side="left", padx=(6, 0))

    # -- networking --------------------------------------------------------- #

    def connect(self):
        host = self.host_var.get().strip()
        port = int(self.port_var.get())
        self._sock = socket.create_connection((host, port), timeout=10)
        self._sock.settimeout(None)
        threading.Thread(target=self._receive_loop, daemon=True).start()

    def _receive_loop(self):
        try:
            while True:
                data = self._sock.recv(4096)
                if not data:
                    break
                for message in self._buffer.feed(data):
                    self._queue.put(message)
        except (OSError, protocol.ProtocolError):
            pass
        self._queue.put({"type": "_disconnected"})

    def _send(self, message):
        if not self._sock:
            self._set_login_status("Not connected.")
            return
        try:
            self._sock.sendall(protocol.encode(message))
        except OSError as exc:
            self._set_login_status(f"Send failed: {exc}")

    # -- actions ------------------------------------------------------------ #

    def _ensure_connected(self):
        if self._sock is None:
            try:
                self.connect()
            except OSError as exc:
                self._set_login_status(f"Could not connect: {exc}")
                return False
        return True

    def do_register(self):
        if not self._ensure_connected():
            return
        self._send({"type": protocol.REGISTER,
                    "username": self.username_var.get().strip(),
                    "password": self.password_var.get()})

    def do_login(self):
        if not self._ensure_connected():
            return
        self._pending_login = True
        self.username = self.username_var.get().strip()
        self._send({"type": protocol.LOGIN,
                    "username": self.username,
                    "password": self.password_var.get()})

    def join_room(self, room):
        room = (room or "").strip()
        if not room:
            return
        self._send({"type": protocol.JOIN, "room": room})

    def _join_selected(self):
        selection = self.rooms_list.curselection()
        if selection:
            self.join_room(self.rooms_list.get(selection[0]))

    def send_message(self, text):
        text = (text or "").strip()
        if not text or not self.room:
            return
        self._send({"type": protocol.MESSAGE, "text": text})
        self.message_var.set("")

    # -- incoming message handling ----------------------------------------- #

    def _drain_queue(self):
        try:
            while True:
                self._handle(self._queue.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._drain_queue)

    def _handle(self, message):
        mtype = message.get("type")
        if mtype == protocol.OK:
            if self._pending_login:
                self._pending_login = False
                self._build_chat()
            else:
                self._set_login_status(message.get("detail", ""), ok=True)
        elif mtype == protocol.ERROR:
            self._pending_login = False
            self._set_login_status(message.get("detail", "Error."))
        elif mtype == protocol.ROOMS:
            self._update_rooms(message.get("rooms", []))
        elif mtype == protocol.HISTORY:
            self.room = message.get("room")
            self._load_history(message)
        elif mtype == protocol.CHAT:
            self._append_chat(message)
        elif mtype == protocol.USER_JOINED:
            self._append_system(f"{message.get('username')} joined the room.")
        elif mtype == protocol.USER_LEFT:
            self._append_system(f"{message.get('username')} left the room.")
        elif mtype == protocol.SYSTEM:
            self._append_system(message.get("text", ""))
        elif mtype == "_disconnected":
            self._append_system("Disconnected from server.")

    # -- rendering ---------------------------------------------------------- #

    def _set_login_status(self, text, ok=False):
        if hasattr(self, "login_status") and self.login_status.winfo_exists():
            self.login_status.configure(text=text, fg="#2e7d32" if ok else "#bf616a")

    def _update_rooms(self, rooms):
        if not hasattr(self, "rooms_list"):
            return
        self.rooms_list.delete(0, tk.END)
        for room in rooms:
            self.rooms_list.insert(tk.END, room)

    def _load_history(self, message):
        self.header_label.configure(text=f"{self.username} \u2014 #{self.room}")
        self.chat_text.configure(state="normal")
        self.chat_text.delete("1.0", tk.END)
        self.chat_text.configure(state="disabled")
        for item in message.get("messages", []):
            self._append_chat(item, notify=False)
        self._append_system(f"\u2014 joined #{self.room} \u2014")

    @staticmethod
    def _fmt_ts(ts):
        try:
            return time.strftime("%H:%M", time.localtime(float(ts)))
        except (TypeError, ValueError):
            return "--:--"

    def _append_chat(self, message, notify=True):
        username = message.get("username", "?")
        text = emoji.render(message.get("text", ""))
        stamp = self._fmt_ts(message.get("ts"))
        line = f"[{stamp}] {username}: {text}\n"
        tag = "me" if username == self.username else None
        self.chat_text.configure(state="normal")
        self.chat_text.insert(tk.END, line, tag)
        self.chat_text.configure(state="disabled")
        self.chat_text.see(tk.END)
        if notify and username != self.username and not self._focused:
            self._notify()

    def _append_system(self, text):
        if not hasattr(self, "chat_text"):
            return
        self.chat_text.configure(state="normal")
        self.chat_text.insert(tk.END, text + "\n", "system")
        self.chat_text.configure(state="disabled")
        self.chat_text.see(tk.END)

    # -- notifications & focus --------------------------------------------- #

    def _set_focus(self, focused):
        self._focused = focused
        if focused:
            self.title("Chat")

    def _notify(self):
        try:
            self.bell()
        except tk.TclError:
            pass
        self.title("\u25cf New message \u2014 Chat")

    def _on_close(self):
        try:
            if self._sock:
                self._sock.close()
        except OSError:
            pass
        self.destroy()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chat client")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    ChatClient(args.host, args.port).mainloop()


if __name__ == "__main__":
    main()
