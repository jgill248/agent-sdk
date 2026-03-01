.PHONY: up down db migrate migration install test dev lint

up:
	docker compose up -d

down:
	docker compose down

db:
	docker compose exec db psql -U postgres -d app

migrate:
	alembic upgrade head

migration:
	alembic revision --autogenerate -m "$(msg)"

install:
	pip install -r requirements.txt

test:
	pytest -v

dev:
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

lint:
	ruff check . --fix
	ruff format .
