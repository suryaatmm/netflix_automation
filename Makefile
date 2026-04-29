.PHONY: help dev dev-watch build build-run run clean

PYTHON := $(if $(wildcard venv/bin/python),venv/bin/python,python3)

help:
	@echo "Netflix Ads Automation Studio - Development Commands"
	@echo ""
	@echo "Usage:"
	@echo "  make dev              Run the app in development mode"
	@echo "  make dev-watch        Run the app with auto-restart on code changes"
	@echo "  make build            Build the final desktop application"
	@echo "  make build-run        Build and immediately run the app"
	@echo "  make run              Run the last built application"
	@echo "  make clean            Remove build artifacts and dist folder"
	@echo "  make help             Show this help message"
	@echo ""
	@echo "Examples:"
	@echo "  make dev              # Quick development with instant changes"
	@echo "  make dev-watch        # Development with auto-restart"
	@echo "  make build            # Create final packaged app"
	@echo "  make build-run        # Build and test the packaged app"

dev:
	$(PYTHON) run_desktop_app.py dev

dev-watch:
	$(PYTHON) run_desktop_app.py dev --watch

build:
	$(PYTHON) run_desktop_app.py build

build-run:
	$(PYTHON) run_desktop_app.py build --run

run:
	open "dist/Netflix Ads Automation Studio.app" 2>/dev/null || \
	echo "⚠️  App not found. Run 'make build' first."

clean:
	rm -rf build/ dist/ .pytest_cache/ *.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	echo "✅ Cleaned up build artifacts"
