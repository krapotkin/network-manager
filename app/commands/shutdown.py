"""Command: SSH Shutdown."""

import asyncio
import logging

from app.config import ServerConfig

logger = logging.getLogger(__name__)


async def ssh_shutdown(server: ServerConfig) -> str:
    """
    Connect to server via SSH and run 'shutdown -h now'.
    
    Uses asyncio subprocess with ssh command (relies on SSH key config).
    
    Args:
        server: Server configuration with SSH credentials.
    
    Returns:
        Status message.
    """
    ssh_conf = server.ssh
    hostname = server.hostname

    cmd = [
        "ssh",
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", f"IdentityFile={ssh_conf.key_path}",
        "-o", f"ConnectTimeout={ssh_conf.timeout}",
        "-p", str(ssh_conf.port),
        f"{ssh_conf.username}@{hostname}",
        "sudo shutdown -h now",
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        
        output = stdout.decode("utf-8", errors="replace").strip()
        error = stderr.decode("utf-8", errors="replace").strip()

        if proc.returncode == 0:
            return f"Shutdown command sent to {hostname}. {output or 'OK'}"
        else:
            return f"SSH command failed (exit {proc.returncode}): {error or output}"
    
    except asyncio.TimeoutError:
        return f"SSH connection timed out for {hostname}"
    except Exception as e:
        logger.error("SSH shutdown error for %s: %s", hostname, e)
        raise RuntimeError(f"SSH shutdown failed: {e}")
