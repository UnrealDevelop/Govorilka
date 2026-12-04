"""Ползунок приватности -> список ICE-серверов. Чистая логика.

Ползунок — единственный вход в инфраструктуру соединения (см. SPEC.md).
Свои серверы не добавляются никогда; списки захардкожены.
"""

from enum import Enum


class PrivacyLevel(str, Enum):
    FULL = "full"              # полная
    RESTRICTED = "restricted"  # ограниченная
    LOW = "low"                # низкая


# Публичные STUN: узнают только внешний IP участников, трафик не релеят.
STUN_URLS = [
    "stun:stun.l.google.com:19302",
    "stun:stun.cloudflare.com:3478",
]

# Публичный TURN (проект openrelay / metered.ca, общедоступные креды).
# Честная оговорка из спеки: ненадёжны, перегружены, могут исчезнуть.
PUBLIC_TURN = [
    {
        "urls": ["turn:openrelay.metered.ca:80", "turn:openrelay.metered.ca:3478"],
        "username": "openrelayproject",
        "credential": "openrelayproject",
    },
    {
        "urls": ["turns:openrelay.metered.ca:443?transport=tcp"],
        "username": "openrelayproject",
        "credential": "openrelayproject",
    },
]


def ice_servers_for(level):
    """Преобразует уровень приватности в список ICE-серверов."""
    if not isinstance(level, PrivacyLevel):
        raise TypeError("уровень приватности должен быть PrivacyLevel")
    if level is PrivacyLevel.FULL:
        return []
    stun = [{"urls": [url]} for url in STUN_URLS]
    if level is PrivacyLevel.RESTRICTED:
        return stun
    return stun + [dict(server) for server in PUBLIC_TURN]
