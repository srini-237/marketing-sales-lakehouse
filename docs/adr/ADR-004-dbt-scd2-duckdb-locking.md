# ADR-004: Kimball SCD Type 2 & Airflow DuckDB Single-Writer Safety
- **Context:** Product price changes overwrite historical revenue accuracy, and DuckDB enforces single-writer OS file locks.
- **Decision:** Use `dbt snapshot` (`strategy='timestamp'`) for `dim_products`/`dim_customers`, incremental `delete+insert` for `fct_sales`, and Airflow `max_active_runs=1` + `max_active_tasks=1`.
- **Consequences:** Point-in-time join accuracy with zero concurrent write lock collisions.
