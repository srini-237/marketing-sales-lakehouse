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
	bash -c 'set -a && source .env && set +a && python -c "from datetime import date, timedelta; from orchestration.run_daily import run_daily_pipeline; s, e = date.fromisoformat("$(START_DATE)"), date.fromisoformat("$(END_DATE)"); [run_daily_pipeline((s + timedelta(days=i)).isoformat()) for i in range((e - s).days + 1)]"'
