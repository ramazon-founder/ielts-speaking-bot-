.PHONY: install lint test clean dev-bot dev-gateway dev-admin dev-orchestrator \
       db-migrate db-upgrade db-downgrade db-reset db-seed \
       format typecheck docker-build docker-up docker-down docker-logs \
       init hooks test-unit test-integration

# ── Installation ──────────────────────────────────────────────────────────

install:
	pip install -r requirements.txt
	pip install -e libs/shared
	pip install -e libs/database
	pip install -e libs/telegram_client

init: install db-upgrade
	@echo "✅ Development environment ready!"

hooks:
	pre-commit install

# ── Development Servers ───────────────────────────────────────────────────

dev-bot:
	uvicorn apps.bot_service.main:app --reload --port 8000

dev-gateway:
	uvicorn apps.api_gateway.main:app --reload --port 8001

dev-admin:
	uvicorn apps.admin_service.main:app --reload --port 8002

dev-orchestrator:
	uvicorn services.orchestrator.main:app --reload --port 8010

dev-all: install db-upgrade
	@echo "Starting all services..."
	@uvicorn apps.bot_service.main:app --reload --port 8000 & \
	uvicorn apps.api_gateway.main:app --reload --port 8001 & \
	uvicorn apps.admin_service.main:app --reload --port 8002 & \
	uvicorn services.orchestrator.main:app --reload --port 8010

# ── Database ──────────────────────────────────────────────────────────────

db-migrate:
	alembic -c libs/database/alembic.ini revision --autogenerate -m "$(m)"

db-upgrade:
	alembic -c libs/database/alembic.ini upgrade head

db-downgrade:
	alembic -c libs/database/alembic.ini downgrade -1

db-reset:
	@echo "⚠️  This will drop all tables. Press Ctrl+C to abort."
	alembic -c libs/database/alembic.ini downgrade base
	alembic -c libs/database/alembic.ini upgrade head
	@echo "✅ Database reset complete"

# ── Quality ───────────────────────────────────────────────────────────────

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .
	ruff check --fix .

typecheck:
	mypy apps services libs --ignore-missing-imports

# ── Testing ───────────────────────────────────────────────────────────────

test:
	pytest tests/ -v --cov=apps --cov=services --cov=libs

test-unit:
	pytest tests/unit/ -v -m unit

test-integration:
	pytest tests/integration/ -v -m integration

test-cov:
	pytest tests/ -v --cov=apps --cov=services --cov=libs --cov-report=html
	@echo "Coverage report: htmlcov/index.html"

# ── Docker ────────────────────────────────────────────────────────────────

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-restart:
	docker-compose down && docker-compose up -d

# ── Cleanup ───────────────────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name '*.egg-info' -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf .mypy_cache .ruff_cache htmlcov coverage.xml .coverage

# ── Utilities ─────────────────────────────────────────────────────────────

env-check:
	@test -f .env || cp .env.example .env 2>/dev/null || touch .env
	@echo "✅ .env file ready"

lint-fix:
	ruff check --fix .
	ruff format .
