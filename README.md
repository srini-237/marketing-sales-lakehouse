# Marketing & Sales Medallion Lakehouse

Production-grade Medallion Lakehouse built with **Python, Backblaze B2, DuckDB (`httpfs`), dbt (SCD Type 2), Apache Airflow, Snowflake, Apache Kafka, PySpark Structured Streaming, and GitHub Actions CI**.

## Architecture Flow
```text
DummyJSON API -> Bronze (B2 Raw JSON) -> Silver (B2 Parquet + Quarantine + run_metadata.json)
                                                   |
        +---------------------+---------------------+
        | (Local / CI)                              | (Cloud Prod)
        v                                           v
DuckDB httpfs Direct Scan              Snowflake External Stage (FinOps DDL)
        +---------------------+---------------------+
                                                   v
Gold Star Schema (dbt): dim_date | dim_products (SCD2) | dim_customers (SCD2) | fct_sales (Incremental)

[Speed Layer] Kafka (`checkout_events`) -> PySpark Structured Streaming (5-min Tumbling Window) -> Gold Aggregates + DLQ
                                                   |
                              12 dbt Tests + reconcile.py Gate + Airflow Lock Safety
```

## Key Engineering Highlights
- **Zero-Download Lakehouse:** DuckDB `httpfs` queries Backblaze B2 Silver Parquet directly via HTTP Range Requests.
- **Data Quality & Governance:** Pydantic validation with order-level FK quarantine cascade and standalone `run_metadata.json` cross-layer reconciliation (`orchestration/reconcile.py`).
- **Historical Accuracy:** Kimball SCD Type 2 snapshots (`snap_products`, `snap_customers`) tracking Day-7 price drift via surrogate keys (`product_sk`) and preserving the 10% zero-order user cohort.
- **Concurrency & CI/CD:** Airflow DAG enforces `max_active_runs=1` and `max_active_tasks=1` for DuckDB single-writer safety; GitHub Actions (`.github/workflows/ci.yml`) runs `ruff`, `pytest`, and offline `dbt build --target ci` on committed fixture Parquet files.
- **Cloud Warehouse Portability & FinOps:** Dual-target dbt architecture (`ci` DuckDB vs. `cloud_prod` Snowflake) via portable `silver_path` macro, paired with `AUTO_SUSPEND = 60` cost guardrails (`warehouse/snowflake_setup.sql`).
- **Real-Time Speed Layer & DLQ:** Kafka producer and PySpark Structured Streaming processor computing 5-minute tumbling window revenue with 10-minute watermarks and Dead Letter Queue quarantine (`streaming/`).
- **Architecture Decision Records (`docs/adr/`):** [ADR-001](docs/adr/ADR-001-b2-duckdb-httpfs-finops.md) | [ADR-002](docs/adr/ADR-002-deterministic-cohort-expansion.md) | [ADR-003](docs/adr/ADR-003-quarantine-cascade-manifest.md) | [ADR-004](docs/adr/ADR-004-dbt-scd2-duckdb-locking.md)

## Quickstart
```bash
make ci                                              # Lint (ruff) + unit tests (pytest) + offline dbt CI build
make run DATE=2026-12-02                             # Run single daily Bronze -> Silver -> Gold pipeline
make backfill START_DATE=2026-12-02 END_DATE=2026-12-08  # Chronological backfill (verifies Day-7 SCD2 drift)
make test DATE=2026-12-08 && make reconcile DATE=2026-12-08
make dbt-docs                                        # Generate interactive dbt lineage catalog
make up                                              # Launch Dockerized Airflow (http://localhost:8080)
python streaming/stream_processor.py --mode test  # Verify PySpark 5-min window aggregation & DLQ
```

## Analytical SQL Showcase
```sql
-- 1. Weekend vs. Weekday Seasonality (via dim_date)
SELECT d.is_weekend, COUNT(DISTINCT f.order_id) AS orders, ROUND(SUM(f.net_amount), 2) AS net_revenue
FROM fct_sales f JOIN dim_date d ON f.transaction_date = d.date_day
GROUP BY 1;

-- 2. SCD Type 2 Day-7 Price Drift Analysis (point-in-time join via product_sk)
SELECT p.product_id, p.price AS historical_price, COUNT(*) AS line_items, ROUND(SUM(f.net_amount), 2) AS revenue
FROM fct_sales f JOIN dim_products p ON f.product_sk = p.product_sk
WHERE p.product_id = 10
GROUP BY 1, 2 ORDER BY 2;

-- 3. Zero-Order Cohort Retention (verifies LEFT JOIN + COALESCE preservation)
SELECT CASE WHEN lifetime_spend = 0 THEN 'Inactive (0 Orders)' ELSE 'Active Buyers' END AS segment, COUNT(*) AS users
FROM dim_customers GROUP BY 1;

-- 4. Discount Effectiveness by Category
SELECT p.category, ROUND(AVG(f.discount_percentage), 2) AS avg_discount_pct, ROUND(SUM(f.net_amount), 2) AS net_revenue
FROM fct_sales f JOIN dim_products p ON f.product_sk = p.product_sk
GROUP BY 1 ORDER BY net_revenue DESC LIMIT 5;
```
