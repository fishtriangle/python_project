---
name: python-fastapi-services
description: "Специфичные инструкции для разработки и поддержки FastAPI-микросервисов с SQLite в проекте python_project."
license: MIT
metadata:
  author: koda
  version: "1.0.0"
  project: python_project
---

# Python FastAPI + SQLite Services

## О проекте

Два FastAPI-сервиса (`todo` и `shorturl`) в директории `python_project/`.
Каждый сервис — самостоятельное приложение с SQLite, упакованное в Docker-контейнер.

## Где лежит код

```
python_project/
├── todo/app/          # ToDo-сервис: CRUD задач
│   ├── main.py
│   ├── models.py
│   └── database.py
├── shorturl/app/      # Short URL-сервис: сокращение ссылок
│   ├── main.py
│   ├── models.py
│   └── database.py
├── tests/             # e2e-тесты
├── AGENTS.md          # общие правила
└── docker-compose.yml
```

## Ключевые правила (повтор AGENTS.md для контекста)

### FastAPI

- Инициализация — только через `lifespan`-контекстный менеджер.
  **Запрещено:** `@app.on_event("startup")` (deprecated).
- `HttpUrl` из `pydantic` — для всех URL от пользователя. **Запрещено:** `AnyUrl`
  (не ограничивает схемы, уязвимость XSS-редиректа).
- `response_model` — описывать все эндпоинты.

### SQLite

- Только stdlib `sqlite3`, параметризованные запросы (`?`).
- `get_db()` — контекстный менеджер с `commit()`/`close()`.
- Аннотация: `Generator[sqlite3.Connection, None, None]` (не `Iterator[...]` —
  deprecated, и не `-> sqlite3.Connection` — ошибка типов).
- `conn.row_factory = sqlite3.Row`.

## Команды (Makefile в корне)

```bash
make install        # .venv + все зависимости
make test           # unit+api обоих сервисов
make test-todo      # только ToDo
make test-shorturl  # только Short URL
make test-e2e       # e2e против живых контейнеров
make test-all       # все тесты
make lint           # mypy по обоим сервисам
make up / make down / make build / make logs / make ps
```

На Linux с Docker Desktop добавьте `DOCKER_ARGS="-c desktop-linux"` к `make up`,
`make build`, `make test-e2e`.

### Docker

- `VOLUME /app/data` — БД всегда в томе.
- Порт внутри контейнера: `80`.

### Тесты

- `cd <service> && python -m pytest -q` — unit + API.
- `python -m pytest tests -v` — e2e против живых контейнеров.
- Фикстура `isolated_db` (autouse) — каждый тест на свежей БД в tmp.

## Зависимости

```
fastapi==0.115.0
uvicorn==0.30.6
pydantic==2.9.0
```

Тесты: `pytest==8.3.3`, `httpx==0.27.2` (в `requirements-dev.txt`).

## Сборка

```bash
docker compose up -d --build
```

Или по отдельности:

```bash
docker build -t todo-service ./todo
docker build -t shorturl-service ./shorturl
```

## Публикация

```bash
docker login
docker tag todo-service <hub-user>/todo-service:1.0.0
docker push <hub-user>/todo-service:1.0.0
```
