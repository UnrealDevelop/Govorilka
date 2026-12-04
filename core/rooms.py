"""Комнаты — локальная концепция: идентификатор, роль, подключённые участники."""

import uuid

MAX_ROOMS = 10
MAX_GUESTS = 3


class RoomError(Exception):
    pass


class RoomFullError(RoomError):
    pass


class RoomLimitError(RoomError):
    pass


class Room:
    def __init__(self, room_id, is_host):
        self.room_id = room_id
        self.is_host = is_host
        # peer_id -> handle. У хоста здесь гости; у гостя — только хост.
        self.peers = {}

    def add_peer(self, peer_id, handle):
        if peer_id in self.peers:
            raise RoomError("участник уже подключён")
        if self.is_host:
            if len(self.peers) >= MAX_GUESTS:
                raise RoomFullError("в комнате уже максимум гостей (3)")
        else:
            if self.peers:
                raise RoomError("гость подключается только к одному хосту")
        self.peers[peer_id] = handle

    def remove_peer(self, peer_id):
        self.peers.pop(peer_id, None)

    def others(self, peer_id):
        """Все участники, кроме указанного (для рассылки)."""
        return [h for pid, h in self.peers.items() if pid != peer_id]


class RoomBook:
    def __init__(self):
        self.rooms = {}

    def create(self, is_host=True):
        """Создать комнату с новым идентификатором (роль хоста)."""
        if len(self.rooms) >= MAX_ROOMS:
            raise RoomLimitError("достигнут лимит комнат (10)")
        room_id = uuid.uuid4().hex[:8]
        room = Room(room_id, is_host)
        self.rooms[room_id] = room
        return room

    def accept(self, room_id, is_host=False):
        """Открыть комнату по чужому приглашению (роль гостя)."""
        if room_id in self.rooms:
            raise RoomError(f"комната {room_id} уже открыта в этой программе")
        room = Room(room_id, is_host)
        self.rooms[room_id] = room
        return room

    def get(self, room_id):
        return self.rooms.get(room_id)

    def remove(self, room_id):
        self.rooms.pop(room_id, None)
