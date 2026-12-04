"""Протокол-конверт сообщений DataChannel. Чистая логика, полностью тестируется.

Ключи конверта ("v", "room_id", "type", "seq", "payload") — часть формата,
передаются между программами участников и не переводятся.
"""

import json

PROTOCOL_VERSION = 1

TEXT = "text"
FILE_META = "file_meta"
FILE_CHUNK = "file_chunk"
FILE_END = "file_end"
FILE_CANCEL = "file_cancel"
STATE = "state"

KNOWN_TYPES = {TEXT, FILE_META, FILE_CHUNK, FILE_END, FILE_CANCEL, STATE}


def is_known_type(msg_type):
    return msg_type in KNOWN_TYPES


def encode(room_id, msg_type, seq, payload):
    """Собирает конверт в строку JSON."""
    if not isinstance(room_id, str) or not room_id:
        raise ValueError("room_id должен быть непустой строкой")
    if not isinstance(msg_type, str):
        raise ValueError("type должен быть строкой")
    if not isinstance(seq, int) or isinstance(seq, bool):
        raise ValueError("seq должен быть целым числом")
    if not isinstance(payload, dict):
        raise ValueError("payload должен быть словарём")
    return json.dumps(
        {
            "v": PROTOCOL_VERSION,
            "room_id": room_id,
            "type": msg_type,
            "seq": seq,
            "payload": payload,
        },
        ensure_ascii=False,
    )


def decode(raw):
    """Разбирает конверт. Испорченное сообщение -> None (ошибки нет, просто игнор)."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("v") != PROTOCOL_VERSION:
        return None
    room_id = data.get("room_id")
    if not isinstance(room_id, str) or not room_id:
        return None
    if not isinstance(data.get("type"), str):
        return None
    seq = data.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool):
        return None
    if not isinstance(data.get("payload"), dict):
        return None
    return data
