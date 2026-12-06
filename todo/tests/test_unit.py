import pytest
from pydantic import ValidationError

from app.database import get_db
from app.models import ItemCreate, ItemOut, ItemUpdate


class TestModels:
    def test_item_create_defaults(self):
        item = ItemCreate(title="Test")
        assert item.title == "Test"
        assert item.description == ""
        assert item.completed is False

    def test_item_create_requires_title(self):
        with pytest.raises(ValidationError):
            ItemCreate()

    def test_item_update_all_optional(self):
        item = ItemUpdate()
        assert item.title is None
        assert item.description is None
        assert item.completed is None

    @pytest.mark.parametrize(
        "payload",
        [
            {"id": 1, "title": "A", "description": "", "completed": False},
            {"id": 2, "title": "B", "description": "desc", "completed": True},
        ],
    )
    def test_item_out_roundtrip(self, payload):
        item = ItemOut(**payload)
        assert item.model_dump() == payload


class TestDatabase:
    def test_init_db_creates_table(self):
        with get_db() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='items'"
            ).fetchall()
        assert len(rows) == 1

    def test_init_db_idempotent(self):
        from app.database import init_db

        init_db()
        init_db()
        with get_db() as conn:
            rows = conn.execute("SELECT COUNT(*) AS c FROM items").fetchone()
        assert rows["c"] == 0

    def test_insert_and_fetch(self):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
                ("Task", "desc", 1),
            )
            row = conn.execute("SELECT * FROM items").fetchone()
        assert row["title"] == "Task"
        assert row["description"] == "desc"
        assert row["completed"] == 1
