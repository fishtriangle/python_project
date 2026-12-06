# Short URL Service

Сервис сокращения ссылок на FastAPI с хранением данных в SQLite.

## Возможности

- Создание коротких ссылок для длинных URL
- Редирект по короткому идентификатору (`307 Temporary Redirect`)
- Статистика по ссылке: полный URL, число переходов, дата создания
- Данные хранятся в SQLite-файле `shorturl.db` в директории `/app/data` (Docker-том)
- Таблица создаётся автоматически при старте
- Документация: Swagger UI `/docs`, ReDoc `/redoc`, OpenAPI-схема `/openapi.json`

## API

| Метод | Путь | Описание | Коды ответа |
|---|---|---|---|
| `GET` | `/` | Информация о сервисе и ссылки на документацию | `200` |
| `POST` | `/shorten` | Создать короткую ссылку | `201`, `422` |
| `GET` | `/{short_id}` | Редирект на полный URL | `307`, `404` |
| `GET` | `/stats/{short_id}` | Информация о ссылке (JSON) | `200`, `404` |

Входной URL валидируется как `HttpUrl` — допускаются только схемы `http` и `https`,
что исключает редиректы на `javascript:`/`data:` и подобные схемы.

### Swagger UI

Документация доступна по адресу `/docs` (Swagger UI).
Там же можно протестировать все эндпоинты прямо в браузере — нажмите кнопку
`Try it out`, заполните тело запроса и нажмите `Execute`.

### Примеры

```bash
# Создать короткую ссылку
curl -X POST http://localhost:8001/shorten \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/very/long/path"}'
# {"short_url":"http://localhost:8001/Ab3dE9x","short_id":"Ab3dE9x"}

# Переход по короткой ссылке (редирект 307)
curl -i http://localhost:8001/Ab3dE9x

# Статистика
curl http://localhost:8001/stats/Ab3dE9x
# {"short_id":"Ab3dE9x","full_url":"https://example.com/very/long/path","clicks":1,"created_at":"..."}
```

## Запуск

### Docker

```bash
docker build -t shorturl-service .
docker volume create shorturl_data
docker run -d --name shorturl_service -p 8001:80 -v shorturl_data:/app/data shorturl-service
```

Данные сохраняются в томе `shorturl_data` и переживают перезапуск контейнера.

### Локально (без Docker)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
DB_DIR=./data uvicorn app.main:app --host 0.0.0.0 --port 8001
```

Переменная `DB_DIR` задаёт директорию для `shorturl.db` (по умолчанию `/app/data`).

## Тесты

```bash
pip install -r ../requirements-dev.txt
python -m pytest -q
```

- `tests/test_unit.py` — валидация URL, генерация `short_id`, слой БД
- `tests/test_api.py` — HTTP-эндпоинты через `TestClient`

Каждый тест использует изолированную SQLite-БД во временной директории.

## Структура

```
shorturl/
├── app/
│   ├── __init__.py
│   ├── main.py       # FastAPI-приложение и роуты
│   ├── models.py     # Pydantic-схемы
│   └── database.py   # Подключение к SQLite, инициализация схемы
├── tests/
├── Dockerfile
├── pytest.ini
└── requirements.txt
```
