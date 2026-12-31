PYTHON = .venv/bin/python
.PHONY: doctor api ui test build

doctor:
	@node -v && npm -v && psql --version && pg_isready -h localhost
	cd backend && $(PYTHON) -V && $(PYTHON) -m pip check

api:
	cd backend && $(PYTHON) -m uvicorn app.main:app --reload --no-access-log

ui:
	cd frontend && npm run dev -- --strictPort

test:
	@case "$$TEST_DATABASE_URL" in */*_test) ;; *) echo "Set TEST_DATABASE_URL ending in _test"; exit 1;; esac
	cd backend && export DATABASE_URL="$$TEST_DATABASE_URL" && $(PYTHON) -m alembic upgrade head && $(PYTHON) -m pytest -q
	cd frontend && npm run lint

build:
	cd frontend && npm run build
