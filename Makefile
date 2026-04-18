.PHONY: install lint test smoke all

install:
	pip install -e "./theta"
	pip install -e "./theta_mvp[dev]"
	cd theta_ui && npm install

lint:
	ruff check theta theta_mvp
	cd theta && mypy theta_core evals tests
	cd theta_ui && npm run build

test:
	pytest theta/tests theta_mvp/tests
	cd theta_ui && npm run test

smoke:
	pwsh ./scripts/smoke-compose.ps1

all: install lint test smoke

install-dev:
	pip install -e "./theta[dev]"
	pip install -e "./theta_mvp[dev]"
	cd theta_ui && npm install

install-sim:
	pip install -e "./theta[sim]"

install-gui:
	pip install -e "./theta[gui]"

install-all:
	pip install -e "./theta[all]"
