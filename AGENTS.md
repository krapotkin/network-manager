# AGENTS.md — AI Agent Instructions

## Project: Network Manager

Python сервис для управления устройствами в локальной сети через REST API и Email.

## Conventions

- Python 3.13+
- Async preferred (FastAPI + asyncio)
- Type hints everywhere
- Logging via `logging` module (not print)
- Pydantic для конфигурации и моделей
- FastAPI для REST API

## Virtual Environment

```bash
source ~/venvs/network-manager/venv/bin/activate
```

## Architecture

```
app/
├── main.py              # FastAPI entrypoint
├── config.py            # Pydantic config models
├── models.py            # Request/response models
├── commands/            # Command handlers
│   ├── status.py        # Server status checks
│   ├── wake.py          # Wake-on-LAN
│   └── shutdown.py      # SSH shutdown
└── channels/
    ├── email.py         # IMAP/SMTP channel
    └── api.py           # REST API routes
```

## Security

- SSH keys mounted via docker volumes, NOT in repo
- Email credentials from environment variables or config
- No secrets in version control
- Validate all user input with Pydantic

## Network Rules

- Ping timeout: 5s
- SSH timeout: 10s
- WoL: broadcast to local network
- Retry failed pings once before marking offline

## Testing

```bash
pytest tests/ -v
```
