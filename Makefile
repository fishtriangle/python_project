# Корневой Makefile проекта python_project.
#
# Быстрый старт:
#   make install      # создать .venv и установить зависимости
#   make test         # тесты обоих сервисов (без Docker)
#   make test-todo    # тесты только ToDo-сервиса
#   make test-e2e     # e2e-тесты против запущенных контейнеров
#   make test-all     # unit + API + e2e
#   make lint         # проверка типов (mypy)
#   make up           # поднять оба сервиса в Docker
#
# Docker Desktop на Linux требует явный контекст — передайте его так:
#   make up DOCKER_ARGS="-c desktop-linux"
#   make test-e2e DOCKER_ARGS="-c desktop-linux"

VENV    ?= .venv
PY      := $(CURDIR)/$(VENV)/bin/python
DOCKER_ARGS ?=
COMPOSE ?= docker $(DOCKER_ARGS) compose

.PHONY: help install check-venv test test-all test-todo test-shorturl test-e2e lint build up down logs ps

help:
	@echo "Доступные цели:"
	@echo "  make install        Создать .venv и установить зависимости"
	@echo "  make test           Тесты обоих сервисов (unit + API, без Docker)"
	@echo "  make test-todo      Тесты ToDo-сервиса"
	@echo "  make test-shorturl  Тесты Short URL-сервиса"
	@echo "  make test-e2e       E2E-тесты против запущенных контейнеров"
	@echo "  make test-all       Все тесты (unit + API + e2e)"
	@echo "  make lint           Проверка типов mypy по обоим сервисам"
	@echo "  make build          Собрать Docker-образы"
	@echo "  make up             Запустить сервисы (docker compose up -d --build)"
	@echo "  make down           Остановить сервисы"
	@echo "  make logs           Логи контейнеров"
	@echo "  make ps             Статус контейнеров"
	@echo ""
	@echo "Docker Desktop на Linux: добавьте DOCKER_ARGS=\"-c desktop-linux\""

install:
	python3 -m venv "$(CURDIR)/$(VENV)"
	"$(PY)" -m pip install --upgrade pip
	"$(PY)" -m pip install -r requirements-dev.txt -r todo/requirements.txt -r shorturl/requirements.txt

check-venv:
	@test -x "$(PY)" || { echo "Окружение $(VENV) не найдено. Выполните: make install" >&2; exit 1; }

# --- Тесты -------------------------------------------------------------------

test: test-todo test-shorturl

test-todo: check-venv
	cd todo && "$(PY)" -m pytest -q

test-shorturl: check-venv
	cd shorturl && "$(PY)" -m pytest -q

test-e2e: check-venv
	DOCKER_ARGS="$(DOCKER_ARGS)" "$(PY)" -m pytest tests -v

test-all: test test-e2e

# --- Качество кода -----------------------------------------------------------

lint: check-venv
	cd todo && "$(PY)" -m mypy app --ignore-missing-imports
	cd shorturl && "$(PY)" -m mypy app --ignore-missing-imports

# --- Docker ------------------------------------------------------------------

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps
