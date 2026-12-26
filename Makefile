VENV ?= .venv
PYTHON := $(VENV)/bin/python
DEV_STAMP := $(VENV)/.dev-installed
BUILD_VERSION := 1.6.1
UNAME_S := $(shell uname -s 2>/dev/null || echo unknown)

.PHONY: setup format lint test check swift-check build verify-wheel release-check ui

setup: $(DEV_STAMP)

$(DEV_STAMP): pyproject.toml
	python3 -m venv $(VENV)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"
	touch $(DEV_STAMP)

format: setup
	$(PYTHON) -m ruff format src tests

lint: setup
	$(PYTHON) -m ruff format --check src tests
	$(PYTHON) -m ruff check src tests

test: setup
	$(PYTHON) -m pytest

check: lint test

swift-check:
ifeq ($(UNAME_S),Darwin)
	swiftc -O src/ai_coding_alerts/assets/popup.swift -o /tmp/ai-coding-alerts-popup-check
	test -x /tmp/ai-coding-alerts-popup-check
else
	@echo "swift-check skipped (not macOS)"
endif

build: setup
	$(PYTHON) -m pip install "build==$(BUILD_VERSION)"
	$(PYTHON) -m build

verify-wheel:
	$(PYTHON) -c "import glob, os, zipfile; wheel = max(glob.glob('dist/*.whl'), key=os.path.getmtime); names = zipfile.ZipFile(wheel).namelist(); missing = [asset for asset in ('popup.swift', 'tk_popup.py', 'webui.html', 'viral-sounds.json') if not any(name.endswith('assets/' + asset) for name in names)]; assert not missing, missing; print('wheel contains all assets')"

release-check: check swift-check build verify-wheel

ui: setup
	$(PYTHON) -m ai_coding_alerts ui
