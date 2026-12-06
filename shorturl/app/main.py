"""Сервис сокращения ссылок с хранением данных в SQLite."""

import secrets
import string
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.database import get_db, init_db
from app.models import ShortenRequest, ShortenResponse, StatsResponse

DESCRIPTION = """
Сервис сокращения ссылок. Короткие ссылки хранятся в SQLite —
файл `shorturl.db` в директории `/app/data` (Docker-том), поэтому ссылки
переживают перезапуск контейнера. Таблица создаётся автоматически при старте.

Принимаются только схемы `http` и `https` — это защищает от редиректов на
`javascript:`/`data:` и подобные схемы.

**Документация:** [Swagger UI](/docs) · [ReDoc](/redoc) · [OpenAPI JSON](/openapi.json)
"""

TAGS_METADATA = [
    {
        "name": "service",
        "description": "Служебная информация о сервисе.",
    },
    {
        "name": "links",
        "description": "Создание коротких ссылок, редиректы и статистика.",
    },
]

# Общие описания ошибок для Swagger UI
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "Короткая ссылка с таким `short_id` не найдена"}
}

ALPHABET = string.ascii_letters + string.digits
SHORT_ID_LENGTH = 7


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Short URL Service",
    version="1.0.0",
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


def _generate_short_id() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(SHORT_ID_LENGTH))


@app.get("/", tags=["service"], summary="Информация о сервисе")
def service_info() -> dict[str, str]:
    """Возвращает версию сервиса и ссылки на документацию."""
    return {
        "service": "Short URL Service",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
    }


@app.post(
    "/shorten",
    response_model=ShortenResponse,
    status_code=201,
    tags=["links"],
    summary="Создать короткую ссылку",
    description=(
        "Принимает полный URL (`http`/`https`) и возвращает сгенерированный "
        "короткий идентификатор и готовый короткий URL."
    ),
)
def shorten(payload: ShortenRequest, request: Request) -> ShortenResponse:
    full_url = str(payload.url)
    with get_db() as conn:
        while True:
            short_id = _generate_short_id()
            exists = conn.execute(
                "SELECT 1 FROM links WHERE short_id = ?", (short_id,)
            ).fetchone()
            if not exists:
                break
        conn.execute(
            "INSERT INTO links (short_id, full_url) VALUES (?, ?)",
            (short_id, full_url),
        )
    short_url = str(request.base_url).rstrip("/") + "/" + short_id
    return ShortenResponse(short_url=short_url, short_id=short_id)


# ВАЖНО: /stats/... должен быть объявлен до /{short_id}, иначе "stats"
# воспримется как short_id
@app.get(
    "/stats/{short_id}",
    response_model=StatsResponse,
    tags=["links"],
    summary="Информация о ссылке",
    description=(
        "Возвращает JSON с полным URL, числом переходов и датой создания. "
        "Счётчик переходов при этом не увеличивается."
    ),
    responses=NOT_FOUND,
)
def stats(short_id: str) -> StatsResponse:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    return StatsResponse(
        short_id=row["short_id"],
        full_url=row["full_url"],
        clicks=row["clicks"],
        created_at=row["created_at"],
    )


@app.get(
    "/{short_id}",
    tags=["links"],
    summary="Переход по короткой ссылке",
    description="Перенаправляет на полный URL (307 Temporary Redirect) и увеличивает счётчик.",
    responses={
        307: {"description": "Редирект на полный URL (заголовок `Location`)."},
        **NOT_FOUND,
    },
)
def redirect(short_id: str) -> RedirectResponse:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short link not found")
        conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE short_id = ?", (short_id,)
        )
    return RedirectResponse(url=row["full_url"], status_code=307)
