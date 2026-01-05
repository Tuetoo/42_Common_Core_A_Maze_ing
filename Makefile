# Python interpreter and pip command
PY      := python3
PIP     := $(PY) -m pip

# Main entry point of the program
MAIN    := a_maze_ing.py

# Configuration file (can be overridden from command line)
# Example: make run CONFIG=other_config.txt
CONFIG  ?= config.txt

# Linting commands
FLAKE8      := flake8 .
MYPY_LINT   := mypy . --warn-return-any --warn-unused-ignores \
               --ignore-missing-imports --disallow-untyped-defs \
               --check-untyped-defs
MYPY_STRICT := mypy . --strict

# Declare phony targets to avoid conflicts with files of the same name
PHONY_TARGETS := install run debug clean lint lint-strict
.PHONY: $(PHONY_TARGETS)

# Install development tools if needed.
# If requirements.txt exists, install from it.
# Otherwise, install flake8 and mypy for local development.
install:
	@$(PIP) install -U pip
	@if [ -f requirements.txt ]; then \
		$(PIP) install -r requirements.txt; \
	else \
		$(PIP) install flake8 mypy; \
	fi

# Run the main program using the configuration file.
run:
	@$(PY) $(MAIN) $(CONFIG)

# Debug the program under the Python debugger (pdb).
debug:
	@$(PY) -m pdb $(MAIN) $(CONFIG)

# Remove Python cache files and type-checker caches.
clean:
	@find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	@rm -rf .mypy_cache .pytest_cache
	@find . -type f -name "*.pyc" -delete

# Run flake8 and mypy with relaxed settings.
lint:
	@$(FLAKE8)
	@$(MYPY_LINT)

# Run flake8 and mypy in strict mode.
# Used to enforce full type correctness.
lint-strict:
	@$(FLAKE8)
	@$(MYPY_STRICT)
