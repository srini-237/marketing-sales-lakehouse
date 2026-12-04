.PHONY: run test reconcile

DATE ?= 2026-12-02

run:
	bash -c "set -a && source .env && set +a && python -m orchestration.run_daily --run-date $(DATE)"

test:
	bash -c "set -a && source .env && set +a && dbt test --project-dir warehouse --profiles-dir warehouse --vars '{"run_date": "$(DATE)"}'"

reconcile:
	bash -c "set -a && source .env && set +a && python -m orchestration.reconcile --run-date $(DATE)"
