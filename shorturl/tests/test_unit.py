import string

import pytest
from pydantic import ValidationError

from app.database import get_db
from app.main import ALPHABET, SHORT_ID_LENGTH, _generate_short_id
from app.models import ShortenRequest


class TestModels:
    def test_valid_http_url(self):
        req = ShortenRequest(url="http://example.com/path")
        assert str(req.url).startswith("http://example.com")

    def test_valid_https_url(self):
        req = ShortenRequest(url="https://example.com/a/b?c=1")
        assert "example.com" in str(req.url)

    @pytest.mark.parametrize(
        "bad_url",
        ["not-a-url", "ftp://example.com/file", "", "javascript:alert(1)"],
    )
    def test_invalid_url_rejected(self, bad_url):
        with pytest.raises(ValidationError):
            ShortenRequest(url=bad_url)

    def test_missing_url_rejected(self):
        with pytest.raises(ValidationError):
            ShortenRequest()


class TestShortId:
    def test_length(self):
        assert len(_generate_short_id()) == SHORT_ID_LENGTH

    def test_alphabet(self):
        allowed = set(string.ascii_letters + string.digits)
        assert set(_generate_short_id()) <= allowed
        assert set(ALPHABET) == allowed

    def test_unique_enough(self):
        ids = {_generate_short_id() for _ in range(200)}
        assert len(ids) > 190


class TestDatabase:
    def test_init_db_creates_table(self):
        with get_db() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='links'"
            ).fetchall()
        assert len(rows) == 1

    def test_insert_and_fetch(self):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO links (short_id, full_url) VALUES (?, ?)",
                ("abc1234", "https://example.com"),
            )
            row = conn.execute(
                "SELECT * FROM links WHERE short_id = ?", ("abc1234",)
            ).fetchone()
        assert row["full_url"] == "https://example.com"
        assert row["clicks"] == 0
        assert row["created_at"]
