.PHONY: run test reconcile backfill

DATE ?= 2026-12-02
START_DATE ?= 2026-12-02
END_DATE ?= 2026-12-08

run:
	bash -c "set -a && source .env && set +a && python -m orchestration.run_daily --run-date $(DATE)"

test:
	bash -c "set -a && source .env && set +a && dbt test --project-dir warehouse --profiles-dir warehouse --vars '{"run_date": "$(DATE)"}'"

reconcile:
	bash -c "set -a && source .env && set +a && python -m orchestration.reconcile --run-date $(DATE)"

backfill:
	bash -c "set -a && source .env && set +a && python -m orchestration.backfill --start-date $(START_DATE) --end-date $(END_DATE)"
