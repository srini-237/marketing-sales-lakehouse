.PHONY: run test reconcile backfill lint unit-test ci dbt-docs up down

DATE ?= 2026-12-02
START_DATE ?= 2026-12-02
END_DATE ?= 2026-12-08

run:
	bash -c "set -a && source .env && set +a && python -m orchestration.run_daily --run-date $(DATE)"

test:
	bash -c "set -a && source .env && set +a && dbt test --project-dir warehouse --profiles-dir warehouse --vars '{\"run_date\": \"$(DATE)\"}'"

reconcile:
	bash -c "set -a && source .env && set +a && python -m orchestration.reconcile --run-date $(DATE)"

backfill:
	bash -c "set -a && source .env && set +a && python -m orchestration.backfill --start-date $(START_DATE) --end-date $(END_DATE)"

lint:
	ruff check . && ruff format --check .

unit-test:
	python -m pytest -v

ci: lint unit-test
	rm -f warehouse/ci_lakehouse.duckdb
	dbt build --project-dir warehouse --profiles-dir warehouse --target ci --vars '{"run_date": "2026-12-02"}'

dbt-docs:
	bash -c "set -a && source .env && set +a && dbt docs generate --project-dir warehouse --profiles-dir warehouse --vars '{\"run_date\": \"$(DATE)\"}'"

up:
	docker compose up -d

down:
	docker compose down
