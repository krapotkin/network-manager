"""Tests for configuration loading."""

from pathlib import Path

import pytest

from app.config import (
    AppConfig,
    EmailConfig,
    ServerConfig,
    ServersConfig,
    SSHConfig,
)


class TestSSHConfig:
    def test_defaults(self):
        cfg = SSHConfig()
        assert cfg.username == "root"
        assert cfg.port == 22
        assert cfg.timeout == 10


class TestServerConfig:
    def test_required_hostname(self):
        cfg = ServerConfig(hostname="192.168.1.1")
        assert cfg.hostname == "192.168.1.1"
        assert cfg.mac == ""

    def test_full(self):
        cfg = ServerConfig(
            hostname="10.0.0.1",
            mac="AA:BB:CC:DD:EE:FF",
            ssh=SSHConfig(username="admin", port=2222),
        )
        assert cfg.ssh.username == "admin"
        assert cfg.ssh.port == 2222


class TestEmailConfig:
    def test_defaults(self):
        cfg = EmailConfig()
        assert cfg.enabled is False
        assert cfg.consent_granted is False
        assert cfg.poll_interval_seconds == 30
        assert cfg.imap_port == 993
        assert cfg.smtp_port == 587


class TestAppConfig:
    def test_defaults(self):
        cfg = AppConfig()
        assert cfg.app_name == "network-manager"
        assert cfg.port == 8000
        assert cfg.host == "0.0.0.0"

    def test_servers_empty_when_no_file(self, tmp_path):
        cfg = AppConfig(servers_file=tmp_path / "nonexistent.yaml")
        assert cfg.servers == {}
