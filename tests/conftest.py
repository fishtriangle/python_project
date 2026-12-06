import os
import shutil
import subprocess

import pytest
import requests

TODO_URL = os.environ.get("TODO_URL", "http://localhost:8000")
SHORTURL_URL = os.environ.get("SHORTURL_URL", "http://localhost:8001")


def _reachable(url: str) -> bool:
    try:
        return requests.get(f"{url}/docs", timeout=3).status_code == 200
    except requests.RequestException:
        return False


@pytest.fixture(scope="session")
def todo_url() -> str:
    if not _reachable(TODO_URL):
        pytest.skip(f"ToDo-сервис недоступен по адресу {TODO_URL}")
    return TODO_URL


@pytest.fixture(scope="session")
def shorturl_url() -> str:
    if not _reachable(SHORTURL_URL):
        pytest.skip(f"Short URL-сервис недоступен по адресу {SHORTURL_URL}")
    return SHORTURL_URL


def _docker_available(container: str) -> bool:
    """Доступен ли Docker CLI и запущен ли контейнер (для теста персистентности)."""
    if shutil.which("docker") is None:
        return False
    docker_args = os.environ.get("DOCKER_ARGS", "").split()
    try:
        result = subprocess.run(
            ["docker", *docker_args, "ps", "-q", "-f", f"name=^/{container}$"],
            capture_output=True,
            timeout=15,
        )
    except (subprocess.SubprocessError, OSError):
        return False
    return result.returncode == 0 and bool(result.stdout.strip())


@pytest.fixture
def restart_container():
    """Перезапуск контейнера для проверки данных в именованном томе."""

    def _restart(container: str) -> None:
        if not _docker_available(container):
            pytest.skip(
                f"Контейнер '{container}' не найден или Docker недоступен"
            )
        docker_args = os.environ.get("DOCKER_ARGS", "").split()
        subprocess.run(
            ["docker", *docker_args, "restart", container],
            check=True,
            capture_output=True,
            timeout=60,
        )

    return _restart
