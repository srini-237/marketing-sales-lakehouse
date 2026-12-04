# Marketing & Sales Medallion Lakehouse

End-to-end data engineering lakehouse built with **Python, Backblaze B2, DuckDB, dbt, and Apache Airflow**.

## Architecture
1. **Bronze Layer (`ingestion/`)**: Idempotent daily ingestion of raw orders, users, and products into Backblaze B2 (`dt=YYYY-MM-DD`).
2. **Silver Layer (`transformation/`)**: Schema enforcement, deduplication, and Parquet serialization with `run_metadata.json` manifests.
3. **Gold Warehouse (`warehouse/`)**: Star schema in DuckDB modeled via dbt:
   - `dim_products`: SCD Type 2 snapshot tracking historical price drift via surrogate keys (`product_sk`).
   - `dim_customers`: Customer dimension with lifetime spend metrics.
   - `fct_sales`: Incremental fact table (`delete+insert` on `transaction_date`) supporting point-in-time joins.
4. **Quality & Orchestration (`orchestration/`, `dags/`)**:
   - 12 dbt schema & custom data tests (`PASS=12, WARN=0`).
   - Cross-layer reconciliation gate (`reconcile.py`) verifying row counts, distinct entities, and zero orphan keys.
   - 1-pass Airflow DAG (`max_active_runs=1`, `depends_on_past=True`) preventing DuckDB concurrent write locks.

## Quickstart
```bash
# Run single daily pipeline
make run DATE=2026-12-02

# Run sequential date-range backfill
make backfill START_DATE=2026-12-02 END_DATE=2026-12-08

# Run dbt tests & Silver-to-Gold reconciliation
make test DATE=2026-12-08
make reconcile DATE=2026-12-08

# Run Gold business analytics
python analytics/run_analytics.py
```
