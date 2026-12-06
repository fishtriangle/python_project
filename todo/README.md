# ToDo Service

REST-сервис для управления списком задач на FastAPI с хранением данных в SQLite.

## Возможности

- CRUD-операции над задачами (`title`, `description`, `completed`)
- Данные хранятся в SQLite-файле `todo.db` в директории `/app/data` (Docker-том)
- Таблица создаётся автоматически при старте
- Документация: Swagger UI `/docs`, ReDoc `/redoc`, OpenAPI-схема `/openapi.json`

## API

| Метод | Путь | Описание | Коды ответа |
|---|---|---|---|
| `GET` | `/` | Информация о сервисе и ссылки на документацию | `200` |
| `POST` | `/items` | Создать задачу | `201`, `422` |
| `GET` | `/items` | Список всех задач | `200` |
| `GET` | `/items/{item_id}` | Задача по ID | `200`, `404` |
| `PUT` | `/items/{item_id}` | Обновить задачу (частичное обновление) | `200`, `404`, `422` |
| `DELETE` | `/items/{item_id}` | Удалить задачу | `204`, `404` |

### Swagger UI

Документация доступна по адресу `/docs` (Swagger UI).
Там же можно протестировать все эндпоинты прямо в браузере — нажмите кнопку
`Try it out`, заполните тело запроса и нажмите `Execute`.

### Примеры

```bash
# Создать задачу
curl -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy milk","description":"2 liters"}'

# Список задач
curl http://localhost:8000/items

# Получить задачу
curl http://localhost:8000/items/1

# Обновить
curl -X PUT http://localhost:8000/items/1 \
  -H "Content-Type: application/json" \
  -d '{"completed":true}'

# Удалить
curl -X DELETE http://localhost:8000/items/1
```

## Запуск

### Docker

```bash
docker build -t todo-service .
docker volume create todo_data
docker run -d --name todo_service -p 8000:80 -v todo_data:/app/data todo-service
```

Данные сохраняются в томе `todo_data` и переживают перезапуск контейнера.

### Локально (без Docker)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
DB_DIR=./data uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Переменная `DB_DIR` задаёт директорию для `todo.db` (по умолчанию `/app/data`).

## Тесты

```bash
pip install -r ../requirements-dev.txt
python -m pytest -q
```

- `tests/test_unit.py` — модели и слой БД
- `tests/test_api.py` — HTTP-эндпоинты через `TestClient`

Каждый тест использует изолированную SQLite-БД во временной директории.

## Структура

```
todo/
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
