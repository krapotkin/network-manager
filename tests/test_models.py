"""Tests for models."""

from app.models import (
    CommandResult,
    ServerInfo,
    ShutdownRequest,
    StatusResponse,
    WakeOnLanRequest,
)


class TestWakeOnLanRequest:
    def test_valid(self):
        req = WakeOnLanRequest(server="web-server")
        assert req.server == "web-server"

    def test_missing_server(self):
        import pytest
        with pytest.raises(Exception):
            WakeOnLanRequest()


class TestShutdownRequest:
    def test_valid(self):
        req = ShutdownRequest(server="db-server")
        assert req.server == "db-server"


class TestServerInfo:
    def test_creation(self):
        info = ServerInfo(name="web", hostname="10.0.0.1", status="online")
        assert info.name == "web"
        assert info.status == "online"


class TestCommandResult:
    def test_success(self):
        result = CommandResult(success=True, command="wake", server="web", message="OK")
        assert result.success is True
        assert result.command == "wake"


class TestStatusResponse:
    def test_creation(self):
        resp = StatusResponse(
            success=True,
            servers=[ServerInfo(name="s1", hostname="1.1.1.1", status="online")],
            message="1/1 online",
        )
        assert len(resp.servers) == 1
        assert resp.message == "1/1 online"
