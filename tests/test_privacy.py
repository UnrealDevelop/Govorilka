"""Тесты ползунка приватности -> список ICE-серверов."""

import pytest

from core.privacy import PrivacyLevel, ice_servers_for


def test_full_has_no_servers():
    assert ice_servers_for(PrivacyLevel.FULL) == []


def test_restricted_only_stun():
    servers = ice_servers_for(PrivacyLevel.RESTRICTED)
    assert len(servers) >= 2
    for s in servers:
        assert s["urls"][0].startswith("stun:")
        assert "turn" not in str(s["urls"])


def test_low_adds_turn():
    servers = ice_servers_for(PrivacyLevel.LOW)
    stun = [s for s in servers if s["urls"][0].startswith("stun:")]
    turn = [s for s in servers if s["urls"][0].startswith("turn")]
    assert len(stun) >= 2
    assert len(turn) >= 1


def test_unknown_level_rejected():
    with pytest.raises(TypeError):
        ice_servers_for("полная")
