.DEFAULT_GOAL := help

PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
PORT ?= 8000
BIND ?= 127.0.0.1
PUBLISH_DIR ?= ../../samanvaya-tagset.github.io/docs
GRAPH_FLAGS ?= --render-graphs

.PHONY: help setup build check paper all serve publish

help:
	@echo "make build    Build the site and internal workbook/LaTeX outputs"
	@echo "make check    Build the site and run its tests"
	@echo "make serve    Build and serve at http://$(BIND):$(PORT)/ (Ctrl-C stops)"
	@echo "make publish  Build, test, and copy public files to $(PUBLISH_DIR)"
	@echo "make paper    Compile/check the paper PDF and package its sources"
	@echo "make all      Build/check the site and build/check the paper"
	@echo "Options: PORT=8001 BIND=127.0.0.1 PUBLISH_DIR=/path/to/docs"
	@echo "publish copies locally; it never commits, pushes, or uploads."

$(VENV_PYTHON):
	$(PYTHON) -m venv "$(VENV)"

$(VENV)/.requirements-installed: requirements.txt | $(VENV_PYTHON)
	"$(VENV_PYTHON)" -m pip install --disable-pip-version-check -r requirements.txt
	"$(VENV_PYTHON)" -c "from pathlib import Path; Path('$(VENV)/.requirements-installed').touch()"

setup: $(VENV)/.requirements-installed

build: setup
	"$(VENV_PYTHON)" build.py $(GRAPH_FLAGS)

check: build
	"$(VENV_PYTHON)" -m unittest discover -s tests -v

paper:
	$(PYTHON) paper/build_paper.py

all: check paper

serve: build
	@echo "Open http://$(BIND):$(PORT)/ — press Ctrl-C to stop."
	"$(VENV_PYTHON)" -m http.server "$(PORT)" --bind "$(BIND)" --directory dist

publish: check
	"$(VENV_PYTHON)" copy_site.py --destination "$(PUBLISH_DIR)"
