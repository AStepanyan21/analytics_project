.PHONY: test test-backend test-frontend

test: test-backend test-frontend

test-backend:
	poetry run pytest -q

test-frontend:
	cd frontend-src && npm test
