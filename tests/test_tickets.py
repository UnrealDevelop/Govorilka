"""Тесты тикетов: упаковка GOVORILKA, отбраковка испорченных, совместимость."""

import json

from core.tickets import decode_ticket, encode_ticket, unpack_ticket

INVITATION = {
    "v": 1, "kind": "invitation", "room_id": "r", "inv": "i1", "peer_id": "h",
    "offer": {"type": "offer", "sdp": "v=0 " + "x" * 200},
}
ANSWER = {
    "v": 1, "kind": "answer", "room_id": "r", "inv": "i1", "peer_id": "g",
    "answer": {"type": "answer", "sdp": "v=0 " + "y" * 200},
}


def test_packed_roundtrip():
    packed = encode_ticket(INVITATION)
    assert packed.startswith("GOVORILKA:")
    assert decode_ticket(packed) == INVITATION


def test_packed_contains_pack_version():
    inner = unpack_ticket(encode_ticket(INVITATION))
    assert inner["pack"] == 1
    # "pack" добавляется при упаковке и не считается порчей остальных полей
    assert inner["room_id"] == INVITATION["room_id"]


def test_packed_is_multiline():
    packed = encode_ticket(INVITATION)
    lines = packed.splitlines()
    assert len(lines) > 1
    for line in lines[1:-1]:
        assert len(line) == 72  # переноска строк строго по 72 символа


def test_survives_messenger_mangling():
    packed = encode_ticket(INVITATION)
    mangled = packed.replace("\n", "  \n  ")
    assert decode_ticket(mangled) == INVITATION
    squeezed = packed.replace("\n", "")
    assert decode_ticket(squeezed) == INVITATION


def test_corruption_rejected():
    packed = encode_ticket(INVITATION)
    bad = packed.replace("A", "B", 1)
    assert unpack_ticket(bad) is None
    assert unpack_ticket(packed[:len(packed) // 2]) is None
    head, check = packed.rsplit(":", 1)
    forged = head + ":" + ("X" if check != "X" else "Y")
    assert unpack_ticket(forged) is None


def test_garbage_rejected():
    assert unpack_ticket("мусор") is None
    assert unpack_ticket(None) is None
    assert unpack_ticket("") is None


def test_raw_json_still_accepted():
    raw = json.dumps(ANSWER, ensure_ascii=False)
    assert decode_ticket(raw) == ANSWER


def test_validate_rejects_broken_fields():
    broken = dict(INVITATION, kind="x")
    assert decode_ticket(encode_ticket(broken)) is None
    broken = dict(INVITATION, v=2)
    assert decode_ticket(encode_ticket(broken)) is None
    broken = dict(INVITATION, pack=2)
    assert decode_ticket(encode_ticket(broken)) is None
    broken = dict(INVITATION, room_id="")
    assert decode_ticket(encode_ticket(broken)) is None
    broken = dict(INVITATION, offer={"type": "answer", "sdp": "v=0"})
    assert decode_ticket(encode_ticket(broken)) is None
    broken = dict(INVITATION)
    del broken["offer"]
    assert decode_ticket(encode_ticket(broken)) is None


def test_both_kinds_roundtrip():
    assert decode_ticket(encode_ticket(ANSWER)) == ANSWER
