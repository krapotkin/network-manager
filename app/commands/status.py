"""Command: check server status."""

import asyncio
import logging
import socket

from app.config import ServerConfig

logger = logging.getLogger(__name__)


async def check_server_status(name: str, server: ServerConfig) -> dict:
    """
    Check if a server is online using ping (ICMP) fallback to TCP port check.
    
    Returns dict with 'status' ('online'/'offline') and 'message'.
    """
    hostname = server.hostname
    timeout = server.ssh.timeout

    # Try ICMP ping first (async via subprocess)
    try:
        proc = await asyncio.create_subprocess_exec(
            "ping", "-c", "1", "-W", "2", hostname,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.wait(), timeout=timeout)

        if proc.returncode == 0:
            return {
                "status": "online",
                "message": f"Reachable via ping"
            }
    except (asyncio.TimeoutError, FileNotFoundError) as e:
        logger.debug("Ping failed for %s: %s", hostname, e)

    # Fallback: try TCP connection to SSH port
    try:
        loop = asyncio.get_running_loop()
        await asyncio.wait_for(
            loop.create_connection(
                lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM),
                hostname,
                server.ssh.port,
            ),
            timeout=timeout,
        )
        return {
            "status": "online",
            "message": f"Reachable via TCP port {server.ssh.port}"
        }
    except Exception as e:
        logger.debug("TCP check failed for %s: %s", hostname, e)
        return {
            "status": "offline",
            "message": f"Unreachable (ping+TCP failed)"
        }


async def status_all(servers: dict[str, ServerConfig]) -> list[dict]:
    """Check status of all configured servers concurrently."""
    tasks = [
        check_server_status(name, server)
        for name, server in servers.items()
    ]
    results = await asyncio.gather(*tasks)

    return [
        {
            "name": name,
            "hostname": server.hostname,
            "mac": server.mac,
            **result
        }
        for (name, server), result in zip(servers.items(), results)
    ]
