"""REST API routes for network manager."""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from app.commands.shutdown import ssh_shutdown
from app.commands.status import status_all
from app.commands.wake import send_wol
from app.config import AppConfig
from app.models import (
    CommandResult,
    ServerInfo,
    ShutdownRequest,
    StatusResponse,
    WakeOnLanRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["network"])


def setup_router(app_config: AppConfig) -> APIRouter:
    """Configure the router with app config closure."""

    @router.get("/status", response_model=StatusResponse)
    async def get_status():
        """Check status of all configured servers."""
        servers = app_config.servers
        if not servers:
            return StatusResponse(
                success=True,
                servers=[],
                message="No servers configured",
            )

        results = await status_all(servers)

        server_infos = []
        for r in results:
            status_icon = "🟢" if r["status"] == "online" else "🔴"
            server_infos.append(
                ServerInfo(
                    name=r["name"],
                    hostname=r["hostname"],
                    status=r["status"],
                    mac=r.get("mac", ""),
                    message=f"{status_icon} {r['message']}",
                )
            )

        online = sum(1 for r in results if r["status"] == "online")
        total = len(results)

        return StatusResponse(
            success=True,
            servers=server_infos,
            message=f"{online}/{total} servers online",
        )

    @router.post("/wake", response_model=CommandResult)
    async def wake_server(req: WakeOnLanRequest):
        """Send Wake-on-LAN magic packet."""
        servers = app_config.servers
        if req.server not in servers:
            raise HTTPException(
                status_code=404,
                detail=f"Server '{req.server}' not found in config",
            )

        server = servers[req.server]
        if not server.mac:
            raise HTTPException(
                status_code=400,
                detail=f"Server '{req.server}' has no MAC address configured",
            )

        try:
            message = await send_wol(server.mac)
            return CommandResult(
                success=True,
                command="wake",
                server=req.server,
                message=message,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                command="wake",
                server=req.server,
                message=str(e),
            )

    @router.post("/shutdown", response_model=CommandResult)
    async def shutdown_server(req: ShutdownRequest):
        """Send SSH shutdown command to server."""
        servers = app_config.servers
        if req.server not in servers:
            raise HTTPException(
                status_code=404,
                detail=f"Server '{req.server}' not found in config",
            )

        server = servers[req.server]
        try:
            message = await ssh_shutdown(server)
            return CommandResult(
                success=True,
                command="shutdown",
                server=req.server,
                message=message,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                command="shutdown",
                server=req.server,
                message=str(e),
            )

    @router.get("/servers")
    async def list_servers() -> list[dict[str, Any]]:
        """List all configured servers (without sensitive SSH info)."""
        servers = app_config.servers
        return [
            {
                "name": name,
                "hostname": s.hostname,
                "mac": s.mac,
            }
            for name, s in servers.items()
        ]

    @router.get("/health")
    async def health():
        """Health check endpoint."""
        return {"status": "ok", "service": app_config.app_name}

    return router
