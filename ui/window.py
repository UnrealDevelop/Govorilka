"""Минимальный UI этапа 1 (tkinter; на этапе 3 заменяется на PySide6).

UI не знает о WebRTC: шлёт команды в очередь и разбирает события.
"""

import asyncio
import queue
import threading

from core.events import post
from core.privacy import PrivacyLevel, ice_servers_for
from core.rooms import RoomError
from core.swarm import Swarm
from core.tickets import TicketError, decode_ticket

DEFAULT_LEVEL = PrivacyLevel.RESTRICTED

MONO = ("Courier New", 9)


class Logic:
    """Логика: крутит asyncio-цикл и выполняет команды из очереди UI."""

    def __init__(self, commands, events):
        self.commands = commands
        self.events = events
        self.level = DEFAULT_LEVEL
        self.swarm = None

    def run_blocking(self):
        asyncio.run(self._run())

    async def _run(self):
        while True:
            try:
                cmd = self.commands.get_nowait()
            except queue.Empty:
                await asyncio.sleep(0.05)
                continue
            await self._handle(cmd)

    def _ensure(self):
        if self.swarm is None:
            self.swarm = Swarm(ice_servers_for(self.level), self.events)
        return self.swarm

    async def _handle(self, cmd):
        kind = cmd.get("kind")
        try:
            if kind == "create_room":
                swarm = self._ensure()
                room_id = await swarm.create_room()
                ticket = await swarm.get_invitation(room_id)
                post(self.events, "invitation", room_id=room_id, ticket=ticket)
            elif kind == "new_invitation":
                if self.swarm is None:
                    raise RoomError("сначала создайте комнату")
                ticket = await self.swarm.get_invitation(cmd["room_id"])
                post(self.events, "invitation", room_id=cmd["room_id"], ticket=ticket)
            elif kind == "add_answer":
                if self.swarm is None:
                    raise RoomError("сначала создайте комнату")
                await self.swarm.add_answer(cmd["answer"])
                post(self.events, "status", tab="host",
                     text="ответ гостя принят — устанавливается соединение")
            elif kind == "accept_invitation":
                swarm = self._ensure()
                room_id = None
                t = decode_ticket(cmd["ticket"])
                if t is not None:
                    room_id = t["room_id"]
                answer = await swarm.accept_invitation(cmd["ticket"])
                post(self.events, "answer_ticket", room_id=room_id, answer=answer)
            elif kind == "broadcast":
                if self.swarm is None:
                    raise RoomError("нет активной комнаты")
                self.swarm.broadcast(cmd["room_id"], cmd["text"])
            else:
                post(self.events, "error", message=f"неизвестная команда: {kind}")
        except (TicketError, RoomError, ValueError) as e:
            post(self.events, "error", message=str(e))
        except Exception as e:
            post(self.events, "error",
                 message=f"внутренняя ошибка: {type(e).__name__}: {e}")


def run_app(build_window):
    import tkinter as tk
    from tkinter import scrolledtext, ttk

    commands = queue.Queue()
    events = queue.Queue()
    logic = Logic(commands, events)
    threading.Thread(target=logic.run_blocking, daemon=True).start()

    window = build_window()
    nb = ttk.Notebook(window)
    nb.pack(fill="both", expand=True)

    room_ids = {"host": None, "guest": None}
    chats = {}  # room_id -> виджет чата

    host_frame = ttk.Frame(nb)
    guest_frame = ttk.Frame(nb)
    nb.add(host_frame, text="Хост")
    nb.add(guest_frame, text="Гость")

    host_status = ttk.Label(host_frame, text="комната не создана")
    host_status.pack(anchor="w", padx=6, pady=2)
    inv_box = scrolledtext.ScrolledText(host_frame, height=9, font=MONO)
    inv_box.pack(fill="x", padx=6, pady=4)
    host_row1 = ttk.Frame(host_frame)
    host_row1.pack(fill="x", padx=6)

    def copy_from(widget):
        text = widget.get("1.0", "end-1c").strip()
        if text:
            window.clipboard_clear()
            window.clipboard_append(text)

    ttk.Button(host_row1, text="Создать комнату",
               command=lambda: commands.put({"kind": "create_room"})).pack(side="left")

    def new_invitation():
        if room_ids["host"]:
            commands.put({"kind": "new_invitation", "room_id": room_ids["host"]})

    ttk.Button(host_row1, text="Новое приглашение (ещё гостю)",
               command=new_invitation).pack(side="left", padx=4)
    ttk.Button(host_row1, text="Скопировать приглашение",
               command=lambda: copy_from(inv_box)).pack(side="left")

    ttk.Label(host_frame, text="Ответ гостя (вставьте строку):").pack(anchor="w", padx=6, pady=(6, 0))
    ans_entry = ttk.Entry(host_frame)
    ans_entry.pack(fill="x", padx=6, pady=2)

    def add_answer():
        commands.put({"kind": "add_answer", "answer": ans_entry.get().strip()})
        ans_entry.delete(0, "end")

    ttk.Button(host_frame, text="Принять ответ гостя", command=add_answer).pack(anchor="w", padx=6)

    host_chat = scrolledtext.ScrolledText(host_frame, height=10, state="disabled")
    host_chat.pack(fill="both", expand=True, padx=6, pady=4)
    host_row2 = ttk.Frame(host_frame)
    host_row2.pack(fill="x", padx=6, pady=4)
    host_entry = ttk.Entry(host_row2)
    host_entry.pack(side="left", fill="x", expand=True)

    def send_host(event=None):
        text = host_entry.get().strip()
        if text and room_ids["host"]:
            commands.put({"kind": "broadcast", "room_id": room_ids["host"], "text": text})
            host_entry.delete(0, "end")

    ttk.Button(host_row2, text="Отправить", command=send_host).pack(side="left", padx=4)
    host_entry.bind("<Return>", send_host)

    # --- вкладка гостя ---
    guest_status = ttk.Label(guest_frame, text="приглашение не получено")
    guest_status.pack(anchor="w", padx=6, pady=2)
    ttk.Label(guest_frame, text="Вставьте приглашение хоста:").pack(anchor="w", padx=6)
    inv_entry = scrolledtext.ScrolledText(guest_frame, height=9, font=MONO)
    inv_entry.pack(fill="x", padx=6, pady=4)

    def connect():
        commands.put({"kind": "accept_invitation",
                      "ticket": inv_entry.get("1.0", "end-1c").strip()})

    ttk.Button(guest_frame, text="Подключиться", command=connect).pack(anchor="w", padx=6)

    ttk.Label(guest_frame, text="Ответ для хоста — верните эту строку хосту:").pack(anchor="w", padx=6, pady=(4, 0))
    ans_box = scrolledtext.ScrolledText(guest_frame, height=9, font=MONO)
    ans_box.pack(fill="x", padx=6, pady=4)
    ttk.Button(guest_frame, text="Скопировать ответ",
               command=lambda: copy_from(ans_box)).pack(anchor="w", padx=6)

    guest_chat = scrolledtext.ScrolledText(guest_frame, height=10, state="disabled")
    guest_chat.pack(fill="both", expand=True, padx=6, pady=4)
    guest_row = ttk.Frame(guest_frame)
    guest_row.pack(fill="x", padx=6, pady=4)
    guest_entry = ttk.Entry(guest_row)
    guest_entry.pack(side="left", fill="x", expand=True)

    def send_guest(event=None):
        text = guest_entry.get().strip()
        if text and room_ids["guest"]:
            commands.put({"kind": "broadcast", "room_id": room_ids["guest"], "text": text})
            guest_entry.delete(0, "end")

    ttk.Button(guest_row, text="Отправить", command=send_guest).pack(side="left", padx=4)
    guest_entry.bind("<Return>", send_guest)

    def log_chat(chat, line):
        chat.configure(state="normal")
        chat.insert("end", line + "\n")
        chat.see("end")
        chat.configure(state="disabled")

    def poll():
        try:
            while True:
                ev = events.get_nowait()
                k = ev["kind"]
                if k == "invitation":
                    room_ids["host"] = ev["room_id"]
                    chats[ev["room_id"]] = host_chat
                    inv_box.delete("1.0", "end")
                    inv_box.insert("1.0", ev["ticket"])
                    host_status.config(
                        text=f"комната {ev['room_id']} — отправьте приглашение гостю")
                elif k == "answer_ticket":
                    if ev["room_id"]:
                        room_ids["guest"] = ev["room_id"]
                        chats[ev["room_id"]] = guest_chat
                    ans_box.delete("1.0", "end")
                    ans_box.insert("1.0", ev["answer"])
                    guest_status.config(text="ответ готов — верните эту строку хосту")
                elif k == "status":
                    if ev.get("tab") == "host":
                        host_status.config(text=ev["text"])
                elif k == "peer_joined":
                    chat = chats.get(ev["room_id"])
                    if chat:
                        log_chat(chat, f"*** участник подключился ({ev['peer_id']})")
                elif k == "conn_state":
                    chat = chats.get(ev["room_id"])
                    if chat:
                        log_chat(chat, f"*** соединение: {ev['state']}")
                elif k == "text":
                    chat = chats.get(ev["room_id"])
                    if chat:
                        log_chat(chat, f"[{ev['peer_id']}] {ev['text']}")
                elif k == "error":
                    log_chat(host_chat, f"ОШИБКА: {ev['message']}")
                    log_chat(guest_chat, f"ОШИБКА: {ev['message']}")
        except queue.Empty:
            pass
        window.after(100, poll)

    poll()
    window.mainloop()
