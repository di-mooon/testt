POSTGRES_HOST ?= localhost
export POSTGRES_HOST

test:
	pytest --cov=. --cov-report html

test-dev:
	pytest -c pytest_dev.ini
