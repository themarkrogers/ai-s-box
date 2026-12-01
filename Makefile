.PHONY: help install lint format test

help:
	@echo "Targets:"
	@echo "  install  Sync runtime + dev dependencies with uv"
	@echo "  lint     Run ruff check"
	@echo "  format   Run ruff format"
	@echo "  test     Run the evaluate_s_box smoke script"

install:
	uv sync --group dev

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	PYTHONPATH=. uv run python -u tests/test_evaluate_s_box.py
