import time
import uuid

import pytest
import requests


def _wait_ready(url: str, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if requests.get(f"{url}/docs", timeout=2).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    pytest.fail(f"Сервис {url} не поднялся за {timeout} секунд")


class TestShortUrlE2E:
    def test_docs_available(self, shorturl_url):
        assert requests.get(f"{shorturl_url}/docs", timeout=5).status_code == 200

    def test_full_flow(self, shorturl_url):
        target = f"https://example.com/e2e/{uuid.uuid4().hex}"

        # shorten
        created = requests.post(
            f"{shorturl_url}/shorten", json={"url": target}, timeout=5
        )
        assert created.status_code == 201
        body = created.json()
        short_id = body["short_id"]
        assert body["short_url"].endswith("/" + short_id)

        # redirect (без следования)
        redirected = requests.get(
            f"{shorturl_url}/{short_id}", allow_redirects=False, timeout=5
        )
        assert redirected.status_code == 307
        assert redirected.headers["location"] == target

        # stats
        stats = requests.get(f"{shorturl_url}/stats/{short_id}", timeout=5)
        assert stats.status_code == 200
        data = stats.json()
        assert data["short_id"] == short_id
        assert data["full_url"] == target
        assert data["clicks"] >= 1

    def test_unknown_id_returns_404(self, shorturl_url):
        resp = requests.get(f"{shorturl_url}/unknown01", timeout=5)
        assert resp.status_code == 404

    def test_invalid_url_rejected(self, shorturl_url):
        resp = requests.post(
            f"{shorturl_url}/shorten", json={"url": "not-a-url"}, timeout=5
        )
        assert resp.status_code == 422

    @pytest.mark.persistence
    def test_data_survives_restart(self, shorturl_url, restart_container):
        target = f"https://example.com/persist/{uuid.uuid4().hex}"
        created = requests.post(
            f"{shorturl_url}/shorten", json={"url": target}, timeout=5
        )
        assert created.status_code == 201
        short_id = created.json()["short_id"]

        restart_container("shorturl_service")
        _wait_ready(shorturl_url)

        stats = requests.get(f"{shorturl_url}/stats/{short_id}", timeout=5)
        assert stats.status_code == 200
        assert stats.json()["full_url"] == target
