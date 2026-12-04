import argparse
import json
import sys

import duckdb

from config.settings import settings
from ingestion.b2_uploader import get_b2_client


def reconcile_run(run_date: str, db_path: str = "warehouse/lakehouse.duckdb") -> None:
    s3 = get_b2_client()
    meta_key = f"silver/metadata/dt={run_date}/run_metadata.json"
    obj = s3.get_object(Bucket=settings.b2_bucket_name, Key=meta_key)
    manifest = json.loads(obj["Body"].read().decode("utf-8"))

    con = duckdb.connect(db_path, read_only=True)
    sales_rows, valid_orders = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM fct_sales WHERE transaction_date = CAST(? AS DATE)",
        [run_date],
    ).fetchone()
    gold_users = con.execute("SELECT COUNT(*) FROM dim_customers").fetchone()[0]
    active_products = con.execute(
        "SELECT COUNT(*) FROM dim_products WHERE is_current = TRUE"
    ).fetchone()[0]
    null_sks = con.execute(
        "SELECT COUNT(*) FROM fct_sales WHERE product_sk IS NULL"
    ).fetchone()[0]
    con.close()

    checks = {
        "line_item_rows": (sales_rows, manifest["silver_carts_row_count"]),
        "distinct_orders": (valid_orders, manifest["expected_valid_orders"]),
        "active_customers": (gold_users, manifest["silver_users_row_count"]),
        "active_products": (active_products, manifest["silver_products_row_count"]),
        "null_product_sks": (null_sks, 0),
    }

    failures = []
    for name, (actual, expected) in checks.items():
        status = "PASS" if actual == expected else "FAIL"
        print(f"[RECONCILE] {name}: actual={actual} vs expected={expected} [{status}]")
        if actual != expected:
            failures.append(name)

    if failures:
        raise RuntimeError(f"Reconciliation failed for {run_date}: {failures}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile Silver manifest against Gold warehouse tables."
    )
    parser.add_argument(
        "--run-date", required=True, help="Logical run date (YYYY-MM-DD)"
    )
    args = parser.parse_args()
    reconcile_run(args.run_date)
    return 0


if __name__ == "__main__":
    sys.exit(main())
