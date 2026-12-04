"""Тикеты: приглашение хоста и ответ гостя — самодостаточные JSON-блоки.

Поля тикета ("kind", "room_id", "inv", "peer_id", "offer", "answer") — часть
формата и не переводятся.
"""

import json

TICKET_VERSION = 1


class TicketError(Exception):
    pass


def encode_ticket(obj):
    return json.dumps(obj, ensure_ascii=False)


def decode_ticket(raw):
    """Разбирает тикет. Испорченный или неполный -> None (UI ругнётся отдельно)."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("v") != TICKET_VERSION:
        return None
    kind = data.get("kind")
    if kind not in ("invitation", "answer"):
        return None
    for key in ("room_id", "inv", "peer_id"):
        if not isinstance(data.get(key), str) or not data[key]:
            return None
    if kind == "invitation":
        sdp_block = data.get("offer")
        need_type = "offer"
    else:
        sdp_block = data.get("answer")
        need_type = "answer"
    if not isinstance(sdp_block, dict):
        return None
    if sdp_block.get("type") != need_type:
        return None
    if not isinstance(sdp_block.get("sdp"), str) or not sdp_block["sdp"]:
        return None
    return data
