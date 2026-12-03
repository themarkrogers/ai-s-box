.PHONY: help install install-notebook lint format test

help:
	@echo "Targets:"
	@echo "  install           Sync runtime + dev dependencies with uv"
	@echo "  install-notebook  Sync runtime + notebook + dev dependency groups"
	@echo "  lint              Run ruff check"
	@echo "  format            Run ruff format"
	@echo "  test              Run pytest evaluation suite"

install:
	uv sync --group dev

install-notebook:
	uv sync --group notebook --group dev

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	PYTHONPATH=. uv run pytest -q
