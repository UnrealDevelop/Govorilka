"""Тикеты: приглашение хоста и ответ гостя — самодостаточные JSON-блоки.

Тикет пересылается через мессенджеры, поэтому хранится в упакованном виде:
префикс GOVORILKA1, сжатие zlib, base64, переноска строк по 72 символа,
контрольная сумма в конце. Упакованный тикет — много"""Тикеты: приглашение хоста и ответ гостя — самодостаточные JSON-блоки.

Тикет пересылается через мессенджеры, поэтому хранится в упакованном виде:
префикс GOVORILKA, сжатие zlib, base64, переноска строк по 72 символа,
контрольная сумма в конце. Упакованный тикет — многострочный блок, который
удобно копировать целиком; принимающая сторона игнорирует переводы строк,
так что даже «разорванная» мессенджером вставка работает.

Версия упаковки (PACK_VERSION) хранится внутри распакованного JSON, а не в
префиксе: префикс остаётся коротким, а будущие версии упаковки смогут
менять внутренний формат, оставаясь узнаваемыми.

Поля тикета ("kind", "room_id", "inv", "peer_id", "offer", "answer") — часть
формата и не переводятся.
"""

import base64
import json
import zlib

TICKET_VERSION = 1   # версия самого протокола тикета (поле "v")
PACK_VERSION = 1     # версия упаковки (поле "pack")
PREFIX = "GOVORILKA"
LINE_WIDTH = 72
CHECK_LEN = 6


class TicketError(Exception):
    pass


def encode_ticket(obj):
    """Упаковывает тикет в пересылаемый блок GOVORILKA."""
    body = dict(obj)
    body["pack"] = PACK_VERSION
    compact = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    blob = zlib.compress(compact.encode("utf-8"), 9)
    b64 = base64.urlsafe_b64encode(blob).decode()
    check = _checksum(blob)
    lines = [b64[i:i + LINE_WIDTH] for i in range(0, len(b64), LINE_WIDTH)]
    return f"{PREFIX}:" + "\n".join(lines) + f":{check}"


def _checksum(blob):
    n = zlib.crc32(blob) & 0xFFFFFFFF
    return base64.b32encode(n.to_bytes(4, "big")).decode().rstrip("=")[:CHECK_LEN]


def unpack_ticket(text):
    """Разбирает блок GOVORILKA. Испорченный или обрезанный -> None.

    Переводы строк, пробелы и табуляции в любом месте игнорируются —
    тикет можно копировать «как есть» из мессенджеров.
    """
    if not isinstance(text, str):
        return None
    stripped = "".join(text.split())
    marker = PREFIX + ":"
    if not stripped.startswith(marker):
        return None
    rest = stripped[len(marker):]
    if rest.count(":") != 1:
        return None
    b64, check = rest.rsplit(":", 1)
    try:
        blob = base64.urlsafe_b64decode(b64.encode())
    except Exception:
        return None
    if _checksum(blob) != check:
        return None  # контрольная сумма не сошлась: блок повреждён
    try:
        return json.loads(zlib.decompress(blob).decode("utf-8"))
    except Exception:
        return None


def decode_ticket(raw):
    """Принимает и упакованный блок, и старый сырой JSON. Испорченный -> None."""
    packed = unpack_ticket(raw)
    if packed is not None:
        return _validate(packed)
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    return _validate(data)


def _validate(data):
    if data.get("v") != TICKET_VERSION:
        return None
    if data.get("pack") != PACK_VERSION:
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
строчный блок, который
удобно копировать целиком; принимающая сторона игнорирует переводы строк,
так что даже «разорванная» мессенджером вставка работает.

Поддерживается и старый «сырой» JSON — обратная совместимость.

Поля тикета ("kind", "room_id", "inv", "peer_id", "offer", "answer") — часть
формата и не переводятся.
"""

import base64
import json
import zlib

TICKET_VERSION = 1
PREFIX = "GOVORILKA1"
LINE_WIDTH = 72
CHECK_LEN = 6


class TicketError(Exception):
    pass


def encode_ticket(obj):
    """Упаковывает тикет в пересылаемый блок GOVORILKA1."""
    compact = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    blob = zlib.compress(compact.encode("utf-8"), 9)
    b64 = base64.urlsafe_b64encode(blob).decode()
    check = _checksum(blob)
    lines = [b64[i:i + LINE_WIDTH] for i in range(0, len(b64), LINE_WIDTH)]
    return f"{PREFIX}:" + "\n".join(lines) + f":{check}"


def _checksum(blob):
    n = zlib.crc32(blob) & 0xFFFFFFFF
    return base64.b32encode(n.to_bytes(4, "big")).decode().rstrip("=")[:CHECK_LEN]


def unpack_ticket(text):
    """Разбирает блок GOVORILKA1. Испорченный или обрезанный -> None.

    Переводы строк, пробелы и табуляции в любом месте игнорируются —
    тикет можно копировать «как есть» из мессенджеров.
    """
    if not isinstance(text, str):
        return None
    stripped = "".join(text.split())
    marker = PREFIX + ":"
    if not stripped.startswith(marker):
        return None
    rest = stripped[len(marker):]
    if rest.count(":") != 1:
        return None
    b64, check = rest.rsplit(":", 1)
    try:
        blob = base64.urlsafe_b64decode(b64.encode())
    except Exception:
        return None
    if _checksum(blob) != check:
        return None  # контрольная сумма не сошлась: блок повреждён
    try:
        return json.loads(zlib.decompress(blob).decode("utf-8"))
    except Exception:
        return None


def decode_ticket(raw):
    """Принимает и упакованный блок, и старый сырой JSON. Испорченный -> None."""
    packed = unpack_ticket(raw)
    if packed is not None:
        return _validate(packed)
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    return _validate(data)


def _validate(data):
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
