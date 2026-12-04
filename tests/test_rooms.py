"""Тесты комнат: лимиты, роли, рассылка."""

import pytest

from core.rooms import (MAX_GUESTS, MAX_ROOMS, RoomBook, RoomError,
                        RoomFullError, RoomLimitError)


def test_create_and_get():
    book = RoomBook()
    room = book.create(is_host=True)
    assert book.get(room.room_id) is room
    assert room.is_host


def test_room_limit():
    book = RoomBook()
    for _ in range(MAX_ROOMS):
        book.create(is_host=True)
    with pytest.raises(RoomLimitError):
        book.create(is_host=True)


def test_guest_capacity_on_host_room():
    book = RoomBook()
    room = book.create(is_host=True)
    for i in range(MAX_GUESTS):
        room.add_peer(f"g{i}", object())
    with pytest.raises(RoomFullError):
        room.add_peer("g9", object())


def test_duplicate_peer_rejected():
    book = RoomBook()
    room = book.create(is_host=True)
    room.add_peer("g1", object())
    with pytest.raises(RoomError):
        room.add_peer("g1", object())


def test_guest_room_takes_single_host():
    book = RoomBook()
    room = book.accept("abc", is_host=False)
    room.add_peer("host", object())
    with pytest.raises(RoomError):
        room.add_peer("host2", object())


def test_others_excludes_sender():
    book = RoomBook()
    room = book.create(is_host=True)
    h1, h2, h3 = object(), object(), object()
    room.add_peer("g1", h1)
    room.add_peer("g2", h2)
    room.add_peer("g3", h3)
    assert room.others("g1") == [h2, h3]
    assert room.others("g3") == [h1, h2]


def test_accept_duplicate_room_rejected():
    book = RoomBook()
    book.accept("abc", is_host=False)
    with pytest.raises(RoomError):
        book.accept("abc", is_host=False)
