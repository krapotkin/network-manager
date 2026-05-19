"""Command: Wake-on-LAN."""

import asyncio
import logging
import socket
import struct

from app.config import ServerConfig

logger = logging.getLogger(__name__)


def build_magic_packet(mac: str) -> bytes:
    """
    Build a Wake-on-LAN magic packet.
    
    Format: 6 bytes 0xFF + 16 repetitions of the MAC address.
    Total: 102 bytes.
    """
    # Parse MAC address (formats: AA:BB:CC:DD:EE:FF or AA-BB-CC-DD-EE-FF)
    mac = mac.replace("-", ":").upper()
    parts = mac.split(":")
    if len(parts) != 6:
        raise ValueError(f"Invalid MAC address: {mac}")

    mac_bytes = bytes(int(p, 16) for p in parts)
    packet = b"\xff" * 6 + mac_bytes * 16
    return packet


async def send_wol(mac: str, broadcast: str = "255.255.255.255", port: int = 9) -> str:
    """
    Send a Wake-on-LAN magic packet via UDP broadcast.
    
    Args:
        mac: MAC address of the target machine.
        broadcast: Broadcast address (default: 255.255.255.255).
        port: UDP port (default: 9).
    
    Returns:
        Status message.
    """
    packet = build_magic_packet(mac)
    loop = asyncio.get_running_loop()

    def _send():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(packet, (broadcast, port))

    try:
        await loop.run_in_executor(None, _send)
        return f"WoL packet sent to MAC {mac} via UDP broadcast"
    except Exception as e:
        logger.error("Failed to send WoL packet: %s", e)
        raise RuntimeError(f"WoL failed: {e}")
