# Network Manager

Сервис для управления устройствами в локальной сети.

## Функционал

- Проверка статуса серверов (ping/SSH)
- Wake-on-LAN (WoL) для включения серверов
- SSH-выключение серверов
- Управление через REST API или email

## Архитектура

```
network-manager/
├── app/                    # Основное приложение
│   ├── __init__.py
│   ├── main.py            # FastAPI приложение
│   ├── config.py          # Конфигурация
│   ├── commands/          # Обработчики команд
│   │   ├── status.py
│   │   ├── wake.py
│   │   └── shutdown.py
│   ├── channels/          # Каналы коммуникации
│   │   ├── email.py       # Email (IMAP/SMTP)
│   │   └── api.py         # REST API
│   └── models.py          # Pydantic модели
├── configs/               # Конфигурационные файлы
│   ├── servers.yaml       # Список серверов
│   └── app.yaml           # Конфигурация приложения
├── tools/                 # Консольные утилиты
│   └── ncm.py             # CLI клиент
├── tests/                 # Тесты
├── scripts/               # Скрипты
├── docs/                  # Документация
├── TASK.md               # Описание задачи
├── docker-compose.yml    # Docker Compose
├── Dockerfile           # Docker образ
├── AGENTS.md            # AI инструкции
└── .gitignore           # Git ignore
```

## Установка

1. Создать виртуальное окружение:
   ```bash
   python3 -m venv ~/venvs/network-manager/venv
   source ~/venvs/network-manager/venv/bin/activate
   pip install -r requirements.txt
   ```

2. Настроить конфигурацию в `configs/servers.yaml` и `configs/app.yaml`.

3. Запустить через docker-compose:
   ```bash
   docker-compose up -d
   ```

## Использование

### Через API

```bash
# Проверка статуса
curl http://localhost:8000/api/status

# Wake-on-LAN
curl -X POST http://localhost:8000/api/wake -d '{"server": "web-server"}'

# Shutdown
curl -X POST http://localhost:8000/api/shutdown -d '{"server": "db-server"}'
```

### Через Email

Отправить письмо на настроенный адрес с командой в теме или теле письма:
```
Subject: status
```

### Через CLI

```bash
python tools/ncm.py --api-url http://localhost:8000 status
```

## Виртуальные окружения

Виртуальные окружения живут в `~/venvs/network-manager/`.
