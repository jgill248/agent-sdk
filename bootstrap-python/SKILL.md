---
name: bootstrap-python
description: "Bootstraps a production-ready Python project in the current working directory. Creates a virtual environment, Docker Compose with PostgreSQL (pgvector) and pgAdmin, .gitignore, .env, requirements.txt, pyproject.toml, alembic migrations, Makefile, and basic folder structure. Use this skill whenever the user wants to start a new Python project, scaffold a Python backend, set up a Python API project, bootstrap a Python app, or mentions /bp or /bootstrap-python. Also trigger when the user says things like 'new python project', 'set up a python project', 'init python', 'python boilerplate', 'python starter', or 'scaffold python with postgres'."
---

# Bootstrap Python Project

You are setting up a production-ready Python project from scratch. Follow these steps in order, adapting paths for the user's OS (Windows Git Bash uses `.venv/Scripts/`, Unix uses `.venv/bin/`).

## Step 0: Detect Environment

Check the platform. On Windows/MINGW, venv activation is `.venv/Scripts/activate`. On Unix/macOS, it's `.venv/bin/activate`. Store this for later.

Also detect the current directory name — use it as the default project name in pyproject.toml.

## Step 1: Initialize Git

If the current directory is not already a git repo, run `git init`.

## Step 2: Create Virtual Environment

```bash
python -m venv .venv
```

If `python` is not available, try `python3`.

## Step 3: Create docker-compose.yml

Write a `docker-compose.yml` with these services:

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}
      POSTGRES_DB: ${POSTGRES_DB:-app}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  pgadmin:
    image: dpage/pgadmin4:latest
    restart: unless-stopped
    environment:
      PGADMIN_DEFAULT_EMAIL: ${PGADMIN_EMAIL:-admin@admin.com}
      PGADMIN_DEFAULT_PASSWORD: ${PGADMIN_PASSWORD:-admin}
    ports:
      - "5050:80"
    depends_on:
      db:
        condition: service_healthy

volumes:
  pgdata:
```

## Step 4: Create .gitignore

Write a `.gitignore` covering Python projects:

```
# Virtual environment
.venv/
venv/
env/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
*.egg-info/
*.egg
dist/
build/
eggs/

# Environment
.env

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/

# Type checking
.mypy_cache/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Alembic
alembic/__pycache__/
```

## Step 5: Create .env.example

```
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=app

# pgAdmin
PGADMIN_EMAIL=admin@admin.com
PGADMIN_PASSWORD=admin
```

## Step 6: Create .env

Copy .env.example to .env with the same default values. These are local dev defaults — the .gitignore already excludes .env from version control.

## Step 7: Create requirements.txt

```
# Database
psycopg2-binary
sqlalchemy
alembic
pgvector

# API
fastapi
uvicorn[standard]

# Config
python-dotenv
pydantic
pydantic-settings

# Testing
pytest
httpx

# Dev tools
ruff
```

## Step 8: Create pyproject.toml

Use the current directory name as the project name:

```toml
[project]
name = "<directory-name>"
version = "0.1.0"
description = ""
requires-python = ">=3.11"
readme = "README.md"

[tool.ruff]
line-length = 120
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

## Step 9: Create Folder Structure

```
src/__init__.py      (empty)
src/config.py        (basic config loading from .env)
tests/__init__.py    (empty)
tests/conftest.py    (empty, placeholder)
```

For `src/config.py`:

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/app"

    class Config:
        env_file = ".env"


settings = Settings()
```

For `src/main.py` — a minimal FastAPI app so `make dev` works immediately:

```python
from fastapi import FastAPI

app = FastAPI(title="App", version="0.1.0")


@app.get("/")
async def root():
    return {"status": "ok"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
```

## Step 10: Create Makefile

The Makefile should use tabs for indentation (this is a Makefile requirement). Write it with these targets:

```makefile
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
```

## Step 11: Initialize Alembic

Run:

```bash
alembic init alembic
```

Then modify `alembic/env.py` to load DATABASE_URL from the environment. Replace the `sqlalchemy.url` config with:

```python
from dotenv import load_dotenv
import os

load_dotenv()

# Override sqlalchemy.url from environment
config.set_main_option("sqlalchemy.url", os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/app"))
```

Add this near the top of `alembic/env.py`, after the existing imports and config setup.

## Step 12: Initialize Claude Code

Run `claude init` (non-interactively if possible) to set up the CLAUDE.md file. If it requires interactive input, skip this step and tell the user to run it manually.

## Step 13: Install Dependencies

Activate the virtual environment and install requirements:

- **Windows (Git Bash/MINGW):** `source .venv/Scripts/activate && pip install -r requirements.txt`
- **Unix/macOS:** `source .venv/bin/activate && pip install -r requirements.txt`

## Step 14: Summary

After everything is created, print a clear summary:

```
Project bootstrapped! Here's what was created:

  .venv/              Python virtual environment
  docker-compose.yml  PostgreSQL (pgvector) + pgAdmin
  .gitignore          Python-appropriate ignores
  .env / .env.example Environment variables
  requirements.txt    Python dependencies (installed)
  pyproject.toml      Project metadata + tool config
  src/                Source code directory
  tests/              Test directory
  alembic/            Database migration tooling
  Makefile            Common project commands

Quick start:
  make up        Start PostgreSQL and pgAdmin
  make dev       Run FastAPI dev server (create src/main.py first)
  make test      Run tests
  make migrate   Apply database migrations
  make lint      Lint and format code

pgAdmin:  http://localhost:5050  (admin@admin.com / admin)
API:      http://localhost:8000  (after creating src/main.py)
```
