# Python Microservices

Два независимых FastAPI-микросервиса с хранением данных в SQLite и упаковкой в Docker.

| Сервис | Порт (хост) | Docker-том | Описание | Подробнее |
|---|---|---|---|---|
| ToDo Service | `8000` | `todo_data` | CRUD-операции над задачами | [todo/README.md](todo/README.md) |
| Short URL Service | `8001` | `shorturl_data` | Сокращение ссылок, редиректы, статистика | [shorturl/README.md](shorturl/README.md) |

Оба сервиса имеют Swagger UI (`/docs`), ReDoc (`/redoc`) и OpenAPI JSON (`/openapi.json`).
Корневой `/` возвращает служебную информацию (версия, ссылки на документацию).

## Структура

```
├── todo/                   # ToDo-сервис (FastAPI + SQLite)
├── shorturl/               # Сервис сокращения ссылок (FastAPI + SQLite)
├── tests/                  # e2e-тесты против запущенных контейнеров
├── docker-compose.yml      # Локальный запуск обоих сервисов с томами
├── Makefile                # Управляющие цели: make test, make lint, make up ...
├── requirements-dev.txt    # Зависимости для тестов и линтинга
└── AGENTS.md               # Инструкции для AI-агентов
```

## Быстрый старт

### Docker Compose

```bash
make up DOCKER_ARGS="-c desktop-linux"
```

### docker run

```bash
docker volume create todo_data
docker volume create shorturl_data

docker build -t todo-service ./todo
docker build -t shorturl-service ./shorturl

docker run -d -p 8000:80 -v todo_data:/app/data todo-service
docker run -d -p 8001:80 -v shorturl_data:/app/data shorturl-service
```

Файлы SQLite лежат в `/app/data`, который объявлен как `VOLUME`, поэтому данные
переживают пересоздание контейнеров.

### Проверка

```bash
# Swagger UI
open http://localhost:8000/docs
open http://localhost:8001/docs

# ToDo
curl -X POST http://localhost:8000/items -H 'Content-Type: application/json' \
     -d '{"title":"Buy milk"}'
curl http://localhost:8000/items

# Short URL
curl -X POST http://localhost:8001/shorten -H 'Content-Type: application/json' \
     -d '{"url":"https://example.com/very/long/path"}'
curl -i http://localhost:8001/<short_id>
curl http://localhost:8001/stats/<short_id>
```

## Команды (Makefile)

Все цели запускаются из корня репозитория. Docker Desktop на Linux требует: `DOCKER_ARGS="-c desktop-linux"`.

| Цель | Описание |
|---|---|
| `make install` | Создать `.venv` и установить зависимости |
| `make test` | Тесты обоих сервисов (unit + API, без Docker) |
| `make test-todo` | Тесты ToDo-сервиса |
| `make test-shorturl` | Тесты Short URL-сервиса |
| `make test-e2e` | E2E-тесты против запущенных контейнеров |
| `make test-all` | Все тесты (unit + API + e2e) |
| `make lint` | Проверка типов (mypy) по обоим сервисам |
| `make build` | Собрать Docker-образы |
| `make up` | Запустить сервисы (`docker compose up -d --build`) |
| `make down` | Остановить сервисы |
| `make logs` | Логи контейнеров (`-f`) |
| `make help` | Показать справку по целям |

## Технологии

- Python 3.12, FastAPI, Pydantic v2, Uvicorn
- SQLite (stdlib `sqlite3`)
- Docker / Docker Compose, именованные тома
- pytest + httpx `TestClient`, mypy (строгой типизации)

