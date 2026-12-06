import uuid
import time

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


class TestTodoE2E:
    def test_docs_available(self, todo_url):
        assert requests.get(f"{todo_url}/docs", timeout=5).status_code == 200

    def test_full_crud_flow(self, todo_url):
        marker = f"e2e-{uuid.uuid4().hex[:8]}"

        # create
        created = requests.post(
            f"{todo_url}/items",
            json={"title": marker, "description": "e2e"},
            timeout=5,
        )
        assert created.status_code == 201
        item = created.json()
        assert item["title"] == marker
        assert item["completed"] is False

        # read one
        fetched = requests.get(f"{todo_url}/items/{item['id']}", timeout=5)
        assert fetched.status_code == 200
        assert fetched.json() == item

        # read list
        listed = requests.get(f"{todo_url}/items", timeout=5)
        assert listed.status_code == 200
        assert any(i["id"] == item["id"] for i in listed.json())

        # update
        updated = requests.put(
            f"{todo_url}/items/{item['id']}",
            json={"completed": True, "title": marker + "-upd"},
            timeout=5,
        )
        assert updated.status_code == 200
        assert updated.json()["completed"] is True
        assert updated.json()["title"] == marker + "-upd"

        # delete
        deleted = requests.delete(f"{todo_url}/items/{item['id']}", timeout=5)
        assert deleted.status_code == 204
        assert requests.get(f"{todo_url}/items/{item['id']}", timeout=5).status_code == 404

    def test_not_found(self, todo_url):
        assert requests.get(f"{todo_url}/items/99999999", timeout=5).status_code == 404

    def test_validation_error(self, todo_url):
        resp = requests.post(f"{todo_url}/items", json={}, timeout=5)
        assert resp.status_code == 422

    @pytest.mark.persistence
    def test_data_survives_restart(self, todo_url, restart_container):
        marker = f"persist-{uuid.uuid4().hex[:8]}"
        created = requests.post(
            f"{todo_url}/items", json={"title": marker}, timeout=5
        )
        assert created.status_code == 201
        item_id = created.json()["id"]

        restart_container("todo_service")
        _wait_ready(todo_url)

        after = requests.get(f"{todo_url}/items/{item_id}", timeout=5)
        assert after.status_code == 200
        assert after.json()["title"] == marker
