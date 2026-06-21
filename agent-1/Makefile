.PHONY: help install dev test lint format db-migrate db-revision docker-up docker-down clean

help:
	@echo "AgentWatch - Multi-Agent Fleet Observability Platform"
	@echo ""
	@echo "Available commands:"
	@echo "  make install       Install dependencies"
	@echo "  make dev           Start development server (requires docker-compose up first)"
	@echo "  make test          Run tests with coverage"
	@echo "  make lint          Run linting (ruff + mypy)"
	@echo "  make format        Format code with ruff"
	@echo "  make db-migrate    Run database migrations"
	@echo "  make db-revision   Create new migration (msg=...)"
	@echo "  make docker-up     Start all services"
	@echo "  make docker-down   Stop all services"
	@echo "  make clean         Clean up temporary files"

install:
	pip install -e ".[dev]"

dev:
	uvicorn agentwatch.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v --cov=agentwatch --cov-report=term-missing --cov-report=html

lint:
	ruff check agentwatch/ tests/
	mypy agentwatch/

format:
	ruff format agentwatch/ tests/
	ruff check --fix agentwatch/ tests/

db-migrate:
	alembic upgrade head

db-revision:
	alembic revision --autogenerate -m "$(msg)"

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov/ .coverage
