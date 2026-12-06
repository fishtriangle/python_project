from pydantic import BaseModel


class ItemCreate(BaseModel):
    title: str
    description: str = ""
    completed: bool = False


class ItemUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None


class ItemOut(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
