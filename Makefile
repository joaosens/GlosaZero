.PHONY: install fixtures test build dev-backend dev-frontend docker-up docker-down

install:
	uv venv backend/.venv --python 3.12
	uv pip install --python backend/.venv/Scripts/python.exe -e "backend[dev]"
	cd frontend && npm install

fixtures:
	backend/.venv/Scripts/python.exe scripts/generate_tiss_fixtures.py

test:
	backend/.venv/Scripts/pytest.exe backend/tests -v

build:
	cd frontend && npx tsc --noEmit && npm run build

dev-backend:
	cd backend && .venv/Scripts/uvicorn.exe app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

docker-up:
	docker compose up --build

docker-down:
	docker compose down
