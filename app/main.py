"""Network Manager — FastAPI application entrypoint."""

import asyncio
import logging
import signal
import sys

from fastapi import FastAPI, HTTPException

from app.channels.api import setup_router
from app.channels.email import EmailChannel
from app.config import AppConfig, load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── Global state ──

app_config: AppConfig | None = None
email_channel: EmailChannel | None = None


async def handle_command(sender: str, command: str, body: str) -> str:
    """
    Parse and execute a command from an email.
    
    Supported commands:
    - status: check all servers
    - wake <name>: send WoL packet
    - shutdown <name>: SSH shutdown
    - help: list commands
    
    Returns response text.
    """
    global app_config
    if not app_config:
        return "Error: application not configured"

    parts = command.strip().lower().split()
    cmd = parts[0]

    if cmd == "help":
        return (
            "Available commands:\n"
            "  status              — Check all server statuses\n"
            "  wake <server>       — Wake-on-LAN\n"
            "  shutdown <server>   — SSH shutdown\n"
            "  help                — Show this message"
        )

    if cmd == "status":
        servers = app_config.servers
        from app.commands.status import status_all

        if not servers:
            return "No servers configured."

        results = await status_all(servers)
        lines = ["Server Status Report:"]
        for r in results:
            icon = "🟢" if r["status"] == "online" else "🔴"
            lines.append(f"  {icon} {r['name']} ({r['hostname']}): {r['message']}")
        return "\n".join(lines)

    if cmd == "wake":
        if len(parts) < 2:
            return "Usage: wake <server_name>"
        server_name = parts[1]
        servers = app_config.servers
        if server_name not in servers:
            return f"Server '{server_name}' not found. Available: {', '.join(servers.keys())}"
        server = servers[server_name]
        if not server.mac:
            return f"Server '{server_name}' has no MAC address configured."
        from app.commands.wake import send_wol
        message = await send_wol(server.mac)
        return f"WoL packet sent to {server_name} ({server.mac}).\n{message}"

    if cmd == "shutdown":
        if len(parts) < 2:
            return "Usage: shutdown <server_name>"
        server_name = parts[1]
        servers = app_config.servers
        if server_name not in servers:
            return f"Server '{server_name}' not found. Available: {', '.join(servers.keys())}"
        server = servers[server_name]
        from app.commands.shutdown import ssh_shutdown
        try:
            message = await ssh_shutdown(server)
            return f"Shutdown command sent to {server_name}.\n{message}"
        except Exception as e:
            return f"Shutdown failed for {server_name}: {e}"

    return f"Unknown command: {cmd}. Send 'help' for available commands."


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    global app_config, email_channel

    app_config = load_config()
    logger.info("Starting %s", app_config.app_name)
    logger.info("Loaded %d servers from config", len(app_config.servers))

    fastapi_app = FastAPI(
        title=app_config.app_name,
        version="1.0.0",
        description="Network device manager with email and API channels",
    )

    # Setup API routes
    api_router = setup_router(app_config)
    fastapi_app.include_router(api_router)

    # Setup email channel
    if app_config.email.enabled:
        email_channel = EmailChannel(
            config=app_config.email,
            command_handler=handle_command,
        )

    @fastapi_app.on_event("startup")
    async def startup():
        if email_channel:
            asyncio.create_task(email_channel.start())

    @fastapi_app.on_event("shutdown")
    async def shutdown():
        if email_channel:
            await email_channel.stop()

    return fastapi_app


# ── CLI entry point ──

def main():
    """Run with uvicorn."""
    import uvicorn

    app = create_app()
    app_config = load_config()

    uvicorn.run(
        app,
        host=app_config.host,
        port=app_config.port,
        log_level="info" if not app_config.debug else "debug",
    )


if __name__ == "__main__":
    main()
