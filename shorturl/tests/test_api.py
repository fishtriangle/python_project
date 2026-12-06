class TestShorten:
    def test_shorten_returns_201(self, client):
        resp = client.post("/shorten", json={"url": "https://example.com/page"})
        assert resp.status_code == 201
        body = resp.json()
        assert body["short_id"]
        assert body["short_url"].endswith("/" + body["short_id"])

    def test_shorten_invalid_url_returns_422(self, client):
        resp = client.post("/shorten", json={"url": "not-a-url"})
        assert resp.status_code == 422

    def test_shorten_generates_unique_ids(self, client):
        ids = set()
        for _ in range(5):
            body = client.post(
                "/shorten", json={"url": "https://example.com"}
            ).json()
            ids.add(body["short_id"])
        assert len(ids) == 5


class TestRedirect:
    def test_redirect_to_full_url(self, client):
        created = client.post(
            "/shorten", json={"url": "https://example.com/target"}
        ).json()
        resp = client.get(f"/{created['short_id']}", follow_redirects=False)
        assert resp.status_code == 307
        assert resp.headers["location"] == "https://example.com/target"

    def test_unknown_short_id_returns_404(self, client):
        resp = client.get("/doesnotexist")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Short link not found"

    def test_redirect_increments_clicks(self, client):
        created = client.post(
            "/shorten", json={"url": "https://example.com"}
        ).json()
        sid = created["short_id"]
        for _ in range(3):
            client.get(f"/{sid}", follow_redirects=False)
        stats = client.get(f"/stats/{sid}").json()
        assert stats["clicks"] == 3


class TestStats:
    def test_stats_returns_link_info(self, client):
        created = client.post(
            "/shorten", json={"url": "https://example.com/info"}
        ).json()
        resp = client.get(f"/stats/{created['short_id']}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["short_id"] == created["short_id"]
        assert body["full_url"] == "https://example.com/info"
        assert body["clicks"] == 0
        assert body["created_at"]

    def test_stats_does_not_increment_clicks(self, client):
        created = client.post(
            "/shorten", json={"url": "https://example.com"}
        ).json()
        sid = created["short_id"]
        client.get(f"/stats/{sid}")
        client.get(f"/stats/{sid}")
        assert client.get(f"/stats/{sid}").json()["clicks"] == 0

    def test_stats_missing_returns_404(self, client):
        resp = client.get("/stats/unknown1")
        assert resp.status_code == 404


class TestDocs:
    def test_swagger_ui_available(self, client):
        resp = client.get("/docs")
        assert resp.status_code == 200
        assert "swagger" in resp.text.lower()

    def test_redoc_available(self, client):
        assert client.get("/redoc").status_code == 200

    def test_openapi_schema(self, client):
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        schema = resp.json()
        assert schema["info"]["title"] == "Short URL Service"
        assert set(schema["paths"]) == {"/", "/shorten", "/stats/{short_id}", "/{short_id}"}
        assert {tag["name"] for tag in schema["tags"]} == {"service", "links"}

    def test_service_info(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        body = resp.json()
        assert body["service"] == "Short URL Service"
        assert body["docs"] == "/docs"

    def test_stats_route_not_shadowed_by_short_id(self, client):
        """Маршрут /stats/... должен матчиться раньше /{short_id}."""
        assert client.get("/stats/unknown1").status_code == 404
        assert client.get("/stats/unknown1").json()["detail"] == "Short link not found"


class TestPersistence:
    def test_links_survive_new_session(self, client):
        created = client.post(
            "/shorten", json={"url": "https://example.com/persist"}
        ).json()
        from fastapi.testclient import TestClient
        from app.main import app

        with TestClient(app) as fresh:
            resp = fresh.get(f"/stats/{created['short_id']}")
            assert resp.status_code == 200
            assert resp.json()["full_url"] == "https://example.com/persist"
