"""Pydantic models for request/response."""

from pydantic import BaseModel, Field


class ServerInfo(BaseModel):
    """Server information."""

    name: str
    hostname: str
    status: str = ""  # "online", "offline", "checking"
    mac: str = ""
    message: str = ""


class WakeOnLanRequest(BaseModel):
    """Wake-on-LAN request."""

    server: str = Field(..., description="Server name from config")


class ShutdownRequest(BaseModel):
    """SSH Shutdown request."""

    server: str = Field(..., description="Server name from config")


class CommandResult(BaseModel):
    """Command execution result."""

    success: bool
    command: str
    server: str = ""
    message: str


class StatusResponse(BaseModel):
    """Status check response."""

    success: bool
    command: str = "status"
    servers: list[ServerInfo] = Field(default_factory=list)
    message: str = ""
