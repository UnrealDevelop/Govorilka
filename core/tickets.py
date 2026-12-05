"""Тикеты: приглашение хоста и ответ гостя — самодостаточные JSON-блоки.#

Тикет пересылается через мессенджеры, поэтому хранится в упакованном виде:
префикс GOVORILKA, сжатие zlib, base64, переноска строк по 72 символа,
контрольная сумма в конце. Упакованный тикет — многострочный блок, который
удобно копировать целиком; принимающая сторона игнорирует переводы строк,
так что даже «разорванная» мессенджером вставка работает.

Версия упаковки (PACK_VERSION) хранится внутри распакованного JSON, а не в
префиксе: префикс остаётся коротким, а будущие версии упаковки смогут
менять внутренний формат, оставаясь узнаваемыми. Поле "pack" существует
только внутри блока и наружу (из decode_ticket) не выходит; сырой JSON
принимается без него — это старый формат и он остаётся рабочим.

Поля тикета ("kind", "room_id", "inv", "peer_id", "offer", "answer") — часть
формата и не переводятся.
"""

import base64
import json
import zlib

TICKET_VERSION = 1   # версия самого протокола тикета (поле "v")
PACK_VERSION = 1     # версия упаковки (поле "pack", только внутри блока)
PREFIX = "GOVORILKA"
LINE_WIDTH = 72
CHECK_LEN = 6


class TicketError(Exception):
    pass


def _checksum(blob):
    n = zlib.crc32(blob) & 0xFFFFFFFF
    return base64.b32encode(n.to_bytes(4, "big")).decode().rstrip("=")[:CHECK_LEN]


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
        if not _validate(packed, packed=True):
            return None
        packed.pop("pack", None)  # упаковочное поле не входит в тикет
        return packed
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    if not _validate(data, packed=False):
        return None
    return data


def _validate(data, packed):
    """Проверяет тикет. Для упакованного блока обязателен корректный "pack"."""
    if data.get("v") != TICKET_VERSION:
        return False
    if packed and data.get("pack") != PACK_VERSION:
        return False
    kind = data.get("kind")
    if kind not in ("invitation", "answer"):
        return False
    for key in ("room_id", "inv", "peer_id"):
        if not isinstance(data.get(key), str) or not data[key]:
            return False
    if kind == "invitation":
        sdp_block = data.get("offer")
        need_type = "offer"
    else:
        sdp_block = data.get("answer")
        need_type = "answer"
    if not isinstance(sdp_block, dict):
        return False
    if sdp_block.get("type") != need_type:
        return False
    if not isinstance(sdp_block.get("sdp"), str) or not sdp_block["sdp"]:
        return False
    return True
