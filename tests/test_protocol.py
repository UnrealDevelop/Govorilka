"""Тесты протокола-конверта."""

import json

from core import protocol


def test_encode_decode_roundtrip():
    raw = protocol.encode("r1", protocol.TEXT, 1, {"text": "привет"})
    msg = protocol.decode(raw)
    assert msg["room_id"] == "r1"
    assert msg["type"] == "text"
    assert msg["seq"] == 1
    assert msg["payload"]["text"] == "привет"


def test_decode_rejects_garbage():
    assert protocol.decode("{не json") is None
    assert protocol.decode("[]") is None
    assert protocol.decode("42") is None
    assert protocol.decode(None) is None


def test_decode_rejects_wrong_version():
    data = json.loads(protocol.encode("r1", protocol.TEXT, 1, {}))
    data["v"] = 2
    assert protocol.decode(json.dumps(data)) is None


def test_decode_rejects_missing_fields():
    assert protocol.decode('{"v":1}') is None
    assert protocol.decode('{"v":1,"room_id":"r","type":"text","seq":1}') is None


def test_unknown_type_still_decodes_and_is_classified():
    raw = protocol.encode("r1", "неизвестный", 5, {})
    msg = protocol.decode(raw)
    assert msg is not None
    assert not protocol.is_known_type(msg["type"])
    assert protocol.is_known_type(protocol.TEXT)
