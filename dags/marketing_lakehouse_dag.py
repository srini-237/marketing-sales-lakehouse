import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = os.getenv("LAKEHOUSE_DIR", "/opt/airflow/project")
VENV_ACTIVATE = (
    f"cd {PROJECT_DIR} "
    "&& ([ -f .venv/bin/activate ] && source .venv/bin/activate || true) "
    "&& set -a && ([ -f .env ] && source .env || true) && set +a"
)
DBT_FLAGS = '--project-dir warehouse --profiles-dir warehouse --vars \'{"run_date": "{{ ds }}"}\''

default_args = {
    "owner": "data-engineering",
    "depends_on_past": True,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="marketing_sales_lakehouse_daily",
    description="End-to-end Bronze -> Silver -> Gold Lakehouse pipeline with SCD2 & Reconciliation",
    default_args=default_args,
    start_date=datetime(2026, 12, 2),
    schedule="0 2 * * *",
    catchup=True,
    max_active_runs=1,
    max_active_tasks=1,
    tags=["lakehouse", "duckdb", "dbt", "medallion"],
) as dag:
    t1_bronze = BashOperator(
        task_id="ingest_bronze_b2",
        bash_command=f"{VENV_ACTIVATE} && python -m ingestion.b2_uploader --run-date {{{{ ds }}}}",
    )
    t2_silver = BashOperator(
        task_id="transform_silver_parquet",
        bash_command=f"{VENV_ACTIVATE} && python -m transformation.cleaner --run-date {{{{ ds }}}}",
    )
    t3_dbt_staging = BashOperator(
        task_id="dbt_run_staging_and_date",
        bash_command=f"{VENV_ACTIVATE} && dbt run --select staging dim_date {DBT_FLAGS}",
    )
    t4_dbt_snapshots = BashOperator(
        task_id="dbt_snapshot_scd2",
        bash_command=f"{VENV_ACTIVATE} && dbt snapshot {DBT_FLAGS}",
    )
    t5_dbt_dims = BashOperator(
        task_id="dbt_run_dimensions",
        bash_command=f"{VENV_ACTIVATE} && dbt run --select dim_customers dim_products {DBT_FLAGS}",
    )
    t6_dbt_fact = BashOperator(
        task_id="dbt_run_fact_sales",
        bash_command=f"{VENV_ACTIVATE} && dbt run --select fct_sales {DBT_FLAGS}",
    )
    t7_dbt_test = BashOperator(
        task_id="dbt_test_gold",
        bash_command=f"{VENV_ACTIVATE} && dbt test {DBT_FLAGS}",
    )
    t8_reconcile = BashOperator(
        task_id="reconcile_silver_to_gold",
        bash_command=f"{VENV_ACTIVATE} && python -m orchestration.reconcile --run-date {{{{ ds }}}}",
    )

    (
        t1_bronze
        >> t2_silver
        >> t3_dbt_staging
        >> t4_dbt_snapshots
        >> t5_dbt_dims
        >> t6_dbt_fact
        >> t7_dbt_test
        >> t8_reconcile
    )
