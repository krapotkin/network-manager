# Network Manager — описание задачи

## Обзор

Небольшой сервис на Python, работающий внутри Docker-контейнера через `docker-compose`.

**Цель:** управление устройствами в локальной сети и мониторинг их состояния.

## Архитектура

```
┌─────────────────────────────────────────────┐
│              docker-compose                  │
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │         network-manager (API)         │  │
│  │  ┌─────────┐  ┌───────────────────┐  │  │
│  │  │  REST   │  │  Email Channel    │  │  │
│  │  │  API    │  │  (IMAP/SMTP)     │  │  │
│  │  └────┬────┘  └────────┬──────────┘  │  │
│  │       └────────┬───────┘              │  │
│  │                ▼                      │  │
│  │         Command Processor             │  │
│  │                │                      │  │
│  │    ┌───────────┼───────────┐          │  │
│  │    ▼           ▼           ▼          │  │
│  │  Status      WoL        SSH           │  │
│  │  Check      Wake      Shutdown        │  │
│  └───────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

## Каналы коммуникации

### 1. REST API (HTTP)
- JSON-интерфейс для взаимодействия с сервисом изнутри контейнера или через сеть.
- Консольная утилита (`tools/`) будет общаться именно через этот API.

### 2. Электронная почта (IMAP/SMTP)
- **Входящие:** сервис периодически опрашивает IMAP-ящик, парсит письма, извлекает команды из тела письма.
- **Исходящие:** сервис отправляет ответы по SMTP (статусы, подтверждение команд и т.д.).
- Реализация вдохновлена паттерном из [nanobot/channels/email.py](https://github.com/utrobinmv/nanobot/blob/dev_2026_03_21/nanobot/channels/email.py).

## Конфигурация

Отдельный конфигурационный файл (`configs/servers.yaml` или `configs/servers.json`) с описанием серверов:

```yaml
servers:
  web-server:
    hostname: "192.168.1.100"
    mac: "AA:BB:CC:DD:EE:FF"
    ssh:
      username: "admin"
      key_path: "/etc/network-manager/ssh/id_ed25519"
      port: 22
  db-server:
    hostname: "192.168.1.101"
    mac: "11:22:33:44:55:66"
    ssh:
      username: "admin"
      key_path: "/etc/network-manager/ssh/id_ed25519"
      port: 22
```

## Команды

### 1. `status` — Проверка статуса серверов

Проверяет, какие серверы работают (ping/SSH), а какие выключены.
Возвращает таблицу с состоянием каждого сервера.

**Пример команды через email:**
```
status
```

**Пример ответа:**
```
Server Status Report:
- web-server (192.168.1.100): 🟢 ONLINE
- db-server (192.168.1.101): 🔴 OFFLINE
```

### 2. `wake <server_name>` — Wake-on-LAN

Отправляет WoL (Magic Packet) на указанный MAC-адрес сервера.
Требует MAC-адрес из конфигурации.

**Пример команды через email:**
```
wake web-server
```

**Пример ответа:**
```
WoL packet sent to web-server (AA:BB:CC:DD:EE:FF).
```

### 3. `shutdown <server_name>` — SSH Shutdown

Подключается по SSH к указанному серверу и выполняет команду `shutdown -h now`.

**Пример команды через email:**
```
shutdown db-server
```

**Пример ответа:**
```
Shutdown command sent to db-server (192.168.1.101).
SSH: Connection to 192.168.1.101 closed.
```

## Консольная утилита

CLI-инструмент в `tools/ncm.py`, который отправляет команды к API сервиса:

```bash
# Проверка статуса
python tools/ncm.py --api-url http://localhost:8000 status

# Включение сервера
python tools/ncm.py --api-url http://localhost:8000 wake web-server

# Выключение сервера
python tools/ncm.py --api-url http://localhost:8000 shutdown db-server
```

## Технологии

- **FastAPI** — REST API сервер
- **asyncio** — асинхронное выполнение
- **pydantic** — валидация конфигурации
- **paramiko** / **asyncssh** — SSH-подключения
- **standard library** — email (IMAP/SMTP), wakeonlan
- **docker-compose** — оркестрация
