import pytest


class TestCreateItem:
    def test_create_returns_201_and_payload(self, client):
        resp = client.post("/items", json={"title": "Buy milk"})
        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == 1
        assert body["title"] == "Buy milk"
        assert body["description"] == ""
        assert body["completed"] is False

    def test_create_with_all_fields(self, client):
        resp = client.post(
            "/items",
            json={"title": "Task", "description": "desc", "completed": True},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["description"] == "desc"
        assert body["completed"] is True

    def test_create_without_title_fails(self, client):
        resp = client.post("/items", json={"description": "no title"})
        assert resp.status_code == 422


class TestListItems:
    def test_empty_list(self, client):
        resp = client.get("/items")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_returns_all_ordered(self, client):
        for title in ("A", "B", "C"):
            client.post("/items", json={"title": title})
        resp = client.get("/items")
        assert [i["title"] for i in resp.json()] == ["A", "B", "C"]


class TestGetItem:
    def test_get_existing(self, client):
        created = client.post("/items", json={"title": "X"}).json()
        resp = client.get(f"/items/{created['id']}")
        assert resp.status_code == 200
        assert resp.json() == created

    def test_get_missing_returns_404(self, client):
        resp = client.get("/items/999")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Item not found"


class TestUpdateItem:
    def test_update_title_only(self, client):
        created = client.post("/items", json={"title": "Old", "description": "d"}).json()
        resp = client.put(f"/items/{created['id']}", json={"title": "New"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["title"] == "New"
        assert body["description"] == "d"

    def test_update_completed(self, client):
        created = client.post("/items", json={"title": "T"}).json()
        resp = client.put(f"/items/{created['id']}", json={"completed": True})
        assert resp.status_code == 200
        assert resp.json()["completed"] is True

    def test_update_missing_returns_404(self, client):
        resp = client.put("/items/999", json={"title": "x"})
        assert resp.status_code == 404

    def test_update_empty_body_keeps_values(self, client):
        created = client.post(
            "/items", json={"title": "Keep", "description": "keep"}
        ).json()
        resp = client.put(f"/items/{created['id']}", json={})
        assert resp.status_code == 200
        assert resp.json()["title"] == "Keep"


class TestDeleteItem:
    def test_delete_then_gone(self, client):
        created = client.post("/items", json={"title": "T"}).json()
        resp = client.delete(f"/items/{created['id']}")
        assert resp.status_code == 204
        assert client.get(f"/items/{created['id']}").status_code == 404

    def test_delete_missing_returns_404(self, client):
        resp = client.delete("/items/999")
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
        assert schema["info"]["title"] == "ToDo Service"
        assert set(schema["paths"]) == {
            "/",
            "/items",
            "/items/{item_id}",
        }
        assert {tag["name"] for tag in schema["tags"]} == {"service", "items"}

    def test_service_info(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        body = resp.json()
        assert body["service"] == "ToDo Service"
        assert body["docs"] == "/docs"


class TestPersistence:
    @pytest.mark.parametrize("n", [1, 3])
    def test_items_survive_new_session(self, client, n):
        for i in range(n):
            client.post("/items", json={"title": f"t{i}"})
        # Новый клиент = новый процесс приложения поверх той же БД
        from fastapi.testclient import TestClient
        from app.main import app

        with TestClient(app) as fresh:
            assert len(fresh.get("/items").json()) == n
