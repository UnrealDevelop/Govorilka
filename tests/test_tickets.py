"""Тесты тикетов: приглашение и ответ, отбраковка испорченных."""

from core.tickets import decode_ticket, encode_ticket

INVITATION = {
    "v": 1, "kind": "invitation", "room_id": "r", "inv": "i1", "peer_id": "h",
    "offer": {"type": "offer", "sdp": "v=0 ..."},
}
ANSWER = {
    "v": 1, "kind": "answer", "room_id": "r", "inv": "i1", "peer_id": "g",
    "answer": {"type": "answer", "sdp": "v=0 ..."},
}


def test_invitation_roundtrip():
    assert decode_ticket(encode_ticket(INVITATION)) == INVITATION


def test_answer_roundtrip():
    assert decode_ticket(encode_ticket(ANSWER)) == ANSWER


def test_rejects_garbage_and_wrong_fields():
    assert decode_ticket("мусор") is None
    assert decode_ticket("{}") is None
    assert decode_ticket("[]") is None
    assert decode_ticket(None) is None
    for field in ("room_id", "inv", "peer_id"):
        broken = dict(INVITATION)
        broken[field] = ""
        assert decode_ticket(broken) is None


def test_rejects_wrong_version():
    broken = dict(INVITATION, v=2)
    assert decode_ticket(broken) is None


def test_rejects_wrong_kind():
    broken = dict(INVITATION, kind="x")
    assert decode_ticket(broken) is None


def test_rejects_sdp_type_mismatch():
    broken = dict(INVITATION, offer={"type": "answer", "sdp": "v=0"})
    assert decode_ticket(broken) is None
    broken = dict(ANSWER, answer={"type": "offer", "sdp": "v=0"})
    assert decode_ticket(broken) is None


def test_rejects_missing_sdp():
    broken = dict(INVITATION)
    del broken["offer"]
    assert decode_ticket(broken) is None
