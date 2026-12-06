"""ToDo-сервис: CRUD-операции над задачами с хранением данных в SQLite."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException

from app.database import get_db, init_db
from app.models import ItemCreate, ItemUpdate, ItemOut

DESCRIPTION = """
REST-сервис для управления списком задач. Данные хранятся в SQLite —
файл `todo.db` в директории `/app/data` (Docker-том), поэтому задачи
переживают перезапуск контейнера. Таблица создаётся автоматически при старте.

**Документация:** [Swagger UI](/docs) · [ReDoc](/redoc) · [OpenAPI JSON](/openapi.json)
"""

TAGS_METADATA = [
    {
        "name": "service",
        "description": "Служебная информация о сервисе.",
    },
    {
        "name": "items",
        "description": "Создание, чтение, обновление и удаление задач.",
    },
]

# Общие описания ошибок для Swagger UI
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "Задача с таким `item_id` не найдена"}
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ToDo Service",
    version="1.0.0",
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


def _row_to_item(row) -> ItemOut:
    return ItemOut(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        completed=bool(row["completed"]),
    )


@app.get("/", tags=["service"], summary="Информация о сервисе")
def service_info() -> dict[str, str]:
    """Возвращает версию сервиса и ссылки на документацию."""
    return {
        "service": "ToDo Service",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
    }


@app.post(
    "/items",
    response_model=ItemOut,
    status_code=201,
    tags=["items"],
    summary="Создать задачу",
    description="Создаёт задачу. `description` по умолчанию пустая, `completed` — `false`.",
)
def create_item(item: ItemCreate) -> ItemOut:
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, int(item.completed)),
        )
        row = conn.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_item(row)


@app.get(
    "/items",
    response_model=list[ItemOut],
    tags=["items"],
    summary="Список всех задач",
    description="Возвращает все задачи в порядке их создания (по возрастанию `id`).",
)
def list_items() -> list[ItemOut]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [_row_to_item(r) for r in rows]


@app.get(
    "/items/{item_id}",
    response_model=ItemOut,
    tags=["items"],
    summary="Получить задачу по ID",
    responses=NOT_FOUND,
)
def get_item(item_id: int) -> ItemOut:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return _row_to_item(row)


@app.put(
    "/items/{item_id}",
    response_model=ItemOut,
    tags=["items"],
    summary="Обновить задачу",
    description=(
        "Частичное обновление: обновляются только переданные поля. "
        "Пустой объект `{}` оставляет задачу без изменений."
    ),
    responses=NOT_FOUND,
)
def update_item(item_id: int, item: ItemUpdate) -> ItemOut:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        title = item.title if item.title is not None else row["title"]
        description = item.description if item.description is not None else row["description"]
        completed = int(item.completed) if item.completed is not None else row["completed"]
        conn.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (title, description, completed, item_id),
        )
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return _row_to_item(row)


@app.delete(
    "/items/{item_id}",
    status_code=204,
    tags=["items"],
    summary="Удалить задачу",
    responses={**NOT_FOUND, 204: {"description": "Задача удалена, тело ответа пустое"}},
)
def delete_item(item_id: int) -> None:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
