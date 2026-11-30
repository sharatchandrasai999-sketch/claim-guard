.PHONY: install test lint demo evals serve frontend build clean

install:
	python -m venv .venv
	.venv/bin/pip install -q --upgrade pip
	.venv/bin/pip install -q -e ".[dev]"
	cd frontend && npm install --no-audit --no-fund

test:
	.venv/bin/python -m pytest -q

lint:
	.venv/bin/python -m ruff check src tests evals
	.venv/bin/python -m ruff format --check src tests evals
	.venv/bin/python -m mypy src

demo:
	.venv/bin/claimguard demo

evals:
	.venv/bin/python evals/run_evals.py

frontend:
	cd frontend && npm run build

serve:
	.venv/bin/claimguard serve

clean:
	rm -rf .venv frontend/dist frontend/node_modules data/claimguard.db
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
