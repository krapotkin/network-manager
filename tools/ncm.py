#!/usr/bin/env python3
"""Network Manager CLI client — communicates with the API."""

import argparse
import json
import sys
from urllib import request, error


def api_call(base_url: str, method: str, endpoint: str, data: dict | None = None) -> dict:
    """Make an API call and return JSON response."""
    url = f"{base_url.rstrip('/')}{endpoint}"
    
    if data:
        body = json.dumps(data).encode("utf-8")
        req = request.Request(url, data=body, method=method)
        req.add_header("Content-Type", "application/json")
    else:
        req = request.Request(url, method=method)
        req.add_header("Accept", "application/json")

    try:
        with request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"Error ({e.code}): {body}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Request failed: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_status(args: argparse.Namespace) -> None:
    """Check server status."""
    result = api_call(args.api_url, "GET", "/api/status")
    
    if not result.get("success"):
        print(f"Status check failed: {result.get('message', 'unknown')}")
        return

    print(f"\n  {result['message']}")
    print()
    
    for server in result.get("servers", []):
        print(f"  {server['name']:20s} ({server['hostname']:15s}) — {server['message']}")
    
    print()


def cmd_wake(args: argparse.Namespace) -> None:
    """Send Wake-on-LAN."""
    if not args.server:
        print("Error: server name required", file=sys.stderr)
        sys.exit(1)
    
    result = api_call(
        args.api_url, "POST", "/api/wake",
        data={"server": args.server}
    )
    
    if result.get("success"):
        print(f"✓ {result['message']}")
    else:
        print(f"✗ {result['message']}")


def cmd_shutdown(args: argparse.Namespace) -> None:
    """Send SSH shutdown."""
    if not args.server:
        print("Error: server name required", file=sys.stderr)
        sys.exit(1)
    
    result = api_call(
        args.api_url, "POST", "/api/shutdown",
        data={"server": args.server}
    )
    
    if result.get("success"):
        print(f"✓ {result['message']}")
    else:
        print(f"✗ {result['message']}")


def cmd_servers(args: argparse.Namespace) -> None:
    """List configured servers."""
    result = api_call(args.api_url, "GET", "/api/servers")
    
    if not result:
        print("No servers configured.")
        return
    
    print(f"\n  Configured servers ({len(result)}):")
    print()
    for s in result:
        print(f"  {s['name']:20s} → {s['hostname']}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Network Manager CLI — manage local network devices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s status                    Check all servers
  %(prog)s wake web-server          Wake up web-server via WoL
  %(prog)s shutdown db-server       Shutdown db-server via SSH
  %(prog)s servers                  List configured servers
        """,
    )
    
    parser.add_argument(
        "--api-url",
        default="http://localhost:8000",
        help="API base URL (default: http://localhost:8000)",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # status
    subparsers.add_parser("status", help="Check all server statuses")
    
    # wake
    wake_parser = subparsers.add_parser("wake", help="Wake-on-LAN")
    wake_parser.add_argument("server", help="Server name to wake")
    
    # shutdown
    shutdown_parser = subparsers.add_parser("shutdown", help="SSH shutdown")
    shutdown_parser.add_argument("server", help="Server name to shutdown")
    
    # servers
    subparsers.add_parser("servers", help="List configured servers")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    commands = {
        "status": cmd_status,
        "wake": cmd_wake,
        "shutdown": cmd_shutdown,
        "servers": cmd_servers,
    }
    
    commands[args.command](args)


if __name__ == "__main__":
    main()
