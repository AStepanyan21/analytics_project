.PHONY: install run parse seed test test-backend test-frontend lint format build-frontend up down

install:
	poetry install
	cd frontend-src && npm ci

run:
	poetry run python manage.py runserver

# usage: make parse QUERY="ноутбук" PAGES=3
parse:
	poetry run python manage.py parse_wb_async "$(QUERY)" --pages $(or $(PAGES),3)

seed:
	poetry run python manage.py seed_demo --count $(or $(COUNT),300)

test: test-backend test-frontend

test-backend:
	poetry run pytest -q

test-frontend:
	cd frontend-src && npm test

lint:
	poetry run black --check .
	poetry run isort --check-only .
	poetry run mypy .
	poetry run python manage.py makemigrations --check --dry-run --settings=analytics_project.settings_test

format:
	poetry run isort .
	poetry run black .

build-frontend:
	cd frontend-src && npm run build

up:
	docker compose up --build -d

down:
	docker compose down
