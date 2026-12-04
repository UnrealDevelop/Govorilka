"""Тесты Swarm: рассылка, fan-out, отбраковка мусора — на фейках без сети."""

import json
from queue import Queue

import pytest

from core import protocol
from core.rooms import RoomBook, RoomError, RoomFullError
from core.swarm import Swarm


class FakeHandle:
    def __init__(self, peer_id, room_id=None):
        self.peer_id = peer_id
        self.room_id = room_id
        self.sent = []

    def send_raw(self, raw):
        self.sent.append(raw)


def make_swarm(book=None):
    return Swarm(ice_servers=[], events=Queue(),
                 book=book if book is not None else RoomBook())


def test_broadcast_reaches_all_guests():
    book = RoomBook()
    room = book.create(is_host=True)
    g1, g2 = FakeHandle("g1"), FakeHandle("g2")
    room.add_peer("g1", g1)
    room.add_peer("g2", g2)
    swarm = make_swarm(book)
    swarm.broadcast(room.room_id, "привет")
    assert len(g1.sent) == 1 and len(g2.sent) == 1
    msg = json.loads(g1.sent[0])
    assert msg["type"] == "text"
    assert msg["payload"]["text"] == "привет"
    assert msg["room_id"] == room.room_id
    assert isinstance(msg["seq"], int)


def test_broadcast_unknown_room_raises():
    with pytest.raises(RoomError):
        make_swarm().broadcast("nope", "x")


def test_route_incoming_fans_out_to_others_only():
    book = RoomBook()
    room = book.create(is_host=True)
    g1, g2, g3 = (FakeHandle("g1", room.room_id),
                  FakeHandle("g2", room.room_id),
                  FakeHandle("g3", room.room_id))
    room.add_peer("g1", g1)
    room.add_peer("g2", g2)
    room.add_peer("g3", g3)
    swarm = make_swarm(book)
    raw = protocol.encode(room.room_id, protocol.TEXT, 1, {"text": "от гостя"})
    swarm.route_incoming(g1, raw)
    assert len(g2.sent) == 1 and len(g3.sent) == 1
    assert g1.sent == []
    event = swarm.events.get_nowait()
    assert event["kind"] == "text" and event["text"] == "от гостя"


def test_route_incoming_ignores_garbage_and_wrong_room():
    book = RoomBook()
    room = book.create(is_host=True)
    g1, g2 = FakeHandle("g1", room.room_id), FakeHandle("g2", room.room_id)
    room.add_peer("g1", g1)
    room.add_peer("g2", g2)
    swarm = make_swarm(book)
    swarm.route_incoming(g1, "мусор")
    swarm.route_incoming(g1, protocol.encode("чужая", protocol.TEXT, 1, {"text": "x"}))
    swarm.route_incoming(g1, protocol.encode(room.room_id, protocol.TEXT, 2, {"bad": 1}))
    assert g1.sent == [] and g2.sent == []
    assert swarm.events.empty()


def test_guest_broadcast_goes_to_host():
    book = RoomBook()
    room = book.accept("rid", is_host=False)
    host_handle = FakeHandle("h1")
    room.add_peer("h1", host_handle)
    make_swarm(book).broadcast("rid", "hi")
    assert json.loads(host_handle.sent[0])["payload"]["text"] == "hi"
