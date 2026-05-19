"""Configuration models."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SSHConfig(BaseModel):
    """SSH connection configuration."""

    username: str = "root"
    key_path: str = "/etc/network-manager/ssh/id_ed25519"
    port: int = 22
    timeout: int = 10


class ServerConfig(BaseModel):
    """Server configuration."""

    hostname: str
    mac: str = ""
    ssh: SSHConfig = Field(default_factory=SSHConfig)


class ServersConfig(BaseModel):
    """Servers configuration file."""

    servers: dict[str, ServerConfig] = Field(default_factory=dict)


class EmailConfig(BaseModel):
    """Email channel configuration (IMAP inbound + SMTP outbound)."""

    enabled: bool = False
    consent_granted: bool = False

    imap_host: str = ""
    imap_port: int = 993
    imap_username: str = ""
    imap_password: str = ""
    imap_mailbox: str = "INBOX"
    imap_use_ssl: bool = True

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    from_address: str = ""

    auto_reply_enabled: bool = True
    poll_interval_seconds: int = 30
    mark_seen: bool = True
    max_body_chars: int = 12000
    subject_prefix: str = "Re: "
    allow_from: list[str] = Field(default_factory=list)


class AppConfig(BaseModel):
    """Application configuration."""

    app_name: str = "network-manager"
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    servers_file: Path = Path("configs/servers.yaml")
    email: EmailConfig = Field(default_factory=EmailConfig)

    @property
    def servers(self) -> dict[str, ServerConfig]:
        """Load servers from config file."""
        if not self.servers_file.exists():
            return {}
        with open(self.servers_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data.get("servers", {})


def load_config(config_path: str | None = None) -> AppConfig:
    """Load configuration from YAML file or env vars."""
    if config_path:
        path = Path(config_path)
    else:
        path = Path("configs/app.yaml")

    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return AppConfig(**data)

    return AppConfig()
