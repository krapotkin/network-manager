"""Tests for Wake-on-LAN magic packet."""

import pytest

from app.commands.wake import build_magic_packet


class TestBuildMagicPacket:
    def test_valid_mac_colon(self):
        packet = build_magic_packet("AA:BB:CC:DD:EE:FF")
        assert len(packet) == 102
        assert packet[:6] == b"\xff" * 6

    def test_valid_mac_dash(self):
        packet = build_magic_packet("AA-BB-CC-DD-EE-FF")
        assert len(packet) == 102
        assert packet[:6] == b"\xff" * 6

    def test_mac_repetition(self):
        mac = bytes([0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF])
        packet = build_magic_packet("AA:BB:CC:DD:EE:FF")
        # 16 repetitions after 6 bytes of 0xFF
        assert packet[6:] == mac * 16

    def test_lowercase_mac(self):
        packet = build_magic_packet("aa:bb:cc:dd:ee:ff")
        assert len(packet) == 102

    def test_invalid_mac(self):
        with pytest.raises(ValueError, match="Invalid MAC"):
            build_magic_packet("NOTAMAC")
