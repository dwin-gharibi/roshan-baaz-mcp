.DEFAULT_GOAL := help
.PHONY: help venv install dev smoke diagrams test lint fmt run clean docker docker-run

VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
IMAGE ?= roshan-baaz-mcp:latest

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

$(PY):
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip

venv: $(PY)

install: $(PY)
	$(PIP) install -e .

dev: $(PY)
	$(PIP) install -e ".[dev]"
	$(PIP) install diagrams

smoke:
	$(PY) scripts/smoke_test.py

test:
	$(PY) -m pytest -q

lint:
	$(VENV)/bin/ruff check src tests

fmt:
	$(VENV)/bin/ruff check --fix src tests

run:
	$(PY) -m roshan_baaz_mcp

docker:
	docker build -t $(IMAGE) .

docker-run:
	docker run --rm -i \
		-e ROSHAN_BAAZ_BASE_URL -e ROSHAN_BAAZ_TOKEN \
		$(IMAGE)
