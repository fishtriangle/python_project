from pydantic import BaseModel, HttpUrl


class ShortenRequest(BaseModel):
    # HttpUrl принимает только http/https — защищает от javascript:/data: редиректов
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_url: str
    short_id: str


class StatsResponse(BaseModel):
    short_id: str
    full_url: str
    clicks: int
    created_at: str
