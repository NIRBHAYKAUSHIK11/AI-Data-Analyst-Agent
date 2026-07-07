.PHONY: help install backend frontend seed test test-coverage migrate docker clean lint

help:
	@echo "AI Data Analyst Agent — make targets"
	@echo "  make install         Install backend + frontend deps"
	@echo "  make backend         Run FastAPI dev server"
	@echo "  make frontend        Run Next.js dev server"
	@echo "  make seed            Load demo datasets + default users"
	@echo "  make migrate         Apply Alembic migrations"
	@echo "  make test            Run pytest suite"
	@echo "  make test-coverage   Run pytest with coverage report"
	@echo "  make lint            ruff check (backend) + next lint (frontend)"
	@echo "  make docker          Start full stack via docker compose"
	@echo "  make clean           Drop caches and build artifacts"

install:
	cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
	cd frontend && npm install

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

seed:
	cd backend && python -m database.seed.run

migrate:
	cd backend && alembic upgrade head

test:
	cd backend && pytest -q

test-coverage:
	cd backend && pytest --cov=app --cov-report=term-missing --cov-fail-under=70

lint:
	cd backend && ruff check app
	cd frontend && npm run lint

docker:
	docker compose up --build

clean:
	rm -rf backend/.venv backend/**/__pycache__ backend/.pytest_cache frontend/.next frontend/node_modules
