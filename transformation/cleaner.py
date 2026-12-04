import argparse
import io
import json
import sys
from datetime import UTC, datetime
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import ValidationError

from config.settings import settings
from ingestion.b2_uploader import build_bronze_key, get_b2_client
from transformation.expander import expand_products, expand_users, generate_daily_carts
from transformation.schemas import CartLineItemRecord, ProductRecord, UserRecord

BRONZE_ENTITIES = ("users", "products", "carts")


def read_bronze_entity(entity: str, run_date: str) -> dict[str, Any]:
    s3 = get_b2_client()
    response = s3.get_object(
        Bucket=settings.b2_bucket_name, Key=build_bronze_key(entity, run_date)
    )
    return json.loads(response["Body"].read().decode("utf-8"))


def read_bronze_partition(run_date: str) -> dict[str, dict[str, Any]]:
    return {entity: read_bronze_entity(entity, run_date) for entity in BRONZE_ENTITIES}


def validate_dimensions(users: list[dict[str, Any]], products: list[dict[str, Any]]):
    valid_users, bad_users = [], []
    for row in users:
        try:
            valid_users.append(UserRecord(**row).model_dump())
        except ValidationError as exc:
            bad_users.append({"record": row, "errors": str(exc)})

    valid_products, bad_products = [], []
    for row in products:
        try:
            valid_products.append(ProductRecord(**row).model_dump())
        except ValidationError as exc:
            bad_products.append({"record": row, "errors": str(exc)})

    return valid_users, bad_users, valid_products, bad_products


def standardize_and_dedup_users(users: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    for u in users:
        clean = {
            **u,
            "first_name": u["first_name"].strip().title(),
            "last_name": u["last_name"].strip().title(),
            "email": u["email"].strip().lower(),
            "gender": u["gender"].strip().lower(),
            "city": u["city"].strip().title(),
            "state": u["state"].strip().title(),
        }
        seen[clean["user_id"]] = clean
    return list(seen.values())


def standardize_and_dedup_products(
    products: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    for p in products:
        clean = {
            **p,
            "title": p["title"].strip().title(),
            "category": p["category"].strip().title(),
            "brand": p["brand"].strip().title(),
        }
        seen[clean["product_id"]] = clean
    return list(seen.values())


def dedup_cart_line_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: dict[tuple[str, int], dict[str, Any]] = {}
    for row in items:
        seen[(row["order_id"], row["product_id"])] = row
    return list(seen.values())


def upload_quarantine_carts(
    quarantined_orders: list[dict[str, Any]], run_date: str
) -> str:
    s3 = get_b2_client()
    key = f"quarantine/carts/dt={run_date}/quarantined_carts.json"
    body = json.dumps(quarantined_orders, ensure_ascii=False).encode("utf-8")
    s3.put_object(
        Bucket=settings.b2_bucket_name,
        Key=key,
        Body=body,
        ContentType="application/json",
    )
    return f"b2://{settings.b2_bucket_name}/{key}"


def validate_and_quarantine_carts(
    carts: list[dict[str, Any]],
    valid_user_ids: set[int],
    valid_product_ids: set[int],
    run_date: str,
    upload_to_b2: bool = True,
) -> tuple[list[dict[str, Any]], int, list[dict[str, Any]]]:
    valid_line_items: list[dict[str, Any]] = []
    valid_order_count = 0
    quarantined_orders: list[dict[str, Any]] = []

    for cart in carts:
        order_id = cart.get("order_id", "UNKNOWN")
        user_id = cart.get("user_id")
        items = cart.get("products") or []

        if not items:
            quarantined_orders.append(
                {"order_id": order_id, "reason": "empty_items", "raw": cart}
            )
            continue
        if user_id not in valid_user_ids:
            quarantined_orders.append(
                {
                    "order_id": order_id,
                    "reason": f"orphan_user_id:{user_id}",
                    "raw": cart,
                }
            )
            continue

        order_valid_items: list[dict[str, Any]] = []
        failure_reason: str | None = None

        for item in items:
            if item.get("product_id") not in valid_product_ids:
                failure_reason = f"orphan_product_id:{item.get('product_id')}"
                break
            try:
                validated = CartLineItemRecord(
                    order_id=order_id,
                    user_id=user_id,
                    transaction_date=cart.get("transaction_date", ""),
                    product_id=item.get("product_id"),
                    quantity=item.get("quantity"),
                    unit_price=item.get("unit_price"),
                    discount_percentage=item.get("discount_percentage"),
                )
                order_valid_items.append(validated.model_dump())
            except ValidationError as exc:
                failure_reason = f"schema_error:{exc.errors()[0]['msg']}"
                break

        if failure_reason is not None:
            quarantined_orders.append(
                {"order_id": order_id, "reason": failure_reason, "raw": cart}
            )
        else:
            valid_line_items.extend(order_valid_items)
            valid_order_count += 1

    assert valid_order_count + len(quarantined_orders) == len(carts), (
        "Order accounting invariant violated!"
    )

    if quarantined_orders and upload_to_b2:
        upload_quarantine_carts(quarantined_orders, run_date)

    return valid_line_items, valid_order_count, quarantined_orders


def upload_parquet_to_b2(records: list[dict[str, Any]], key: str) -> str:
    s3 = get_b2_client()
    table = pa.Table.from_pylist(records)
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    s3.put_object(
        Bucket=settings.b2_bucket_name,
        Key=key,
        Body=buffer.getvalue(),
        ContentType="application/octet-stream",
    )
    return f"b2://{settings.b2_bucket_name}/{key}"


def run_silver_pipeline(run_date: str) -> dict[str, Any]:
    raw = read_bronze_partition(run_date)
    expanded_users = expand_users(raw["users"]["data"])
    expanded_products = expand_products(raw["products"]["data"], run_date)
    daily_carts = generate_daily_carts(expanded_users, expanded_products, run_date)

    valid_users, _, valid_products, _ = validate_dimensions(
        expanded_users, expanded_products
    )
    clean_users = standardize_and_dedup_users(valid_users)
    clean_products = standardize_and_dedup_products(valid_products)

    raw_line_items, valid_orders, quarantined_orders = validate_and_quarantine_carts(
        daily_carts,
        {u["user_id"] for u in clean_users},
        {p["product_id"] for p in clean_products},
        run_date,
        upload_to_b2=True,
    )
    clean_carts = dedup_cart_line_items(raw_line_items)

    u_uri = upload_parquet_to_b2(
        clean_users, f"silver/users/dt={run_date}/clean_users.parquet"
    )
    p_uri = upload_parquet_to_b2(
        clean_products, f"silver/products/dt={run_date}/clean_products.parquet"
    )
    c_uri = upload_parquet_to_b2(
        clean_carts, f"silver/carts/dt={run_date}/clean_carts.parquet"
    )

    manifest = {
        "run_date": run_date,
        "expected_valid_orders": valid_orders,
        "quarantined_orders": len(quarantined_orders),
        "silver_carts_row_count": len(clean_carts),
        "silver_users_row_count": len(clean_users),
        "silver_products_row_count": len(clean_products),
        "generated_at_utc": datetime.now(UTC).isoformat(),
    }
    s3 = get_b2_client()
    meta_key = f"silver/metadata/dt={run_date}/run_metadata.json"
    s3.put_object(
        Bucket=settings.b2_bucket_name,
        Key=meta_key,
        Body=json.dumps(manifest, indent=2).encode("utf-8"),
        ContentType="application/json",
    )

    print(f"[SILVER] users: {len(clean_users)} -> {u_uri}")
    print(f"[SILVER] products: {len(clean_products)} -> {p_uri}")
    print(f"[SILVER] carts: {len(clean_carts)} -> {c_uri}")
    print(f"[SILVER] manifest -> b2://{settings.b2_bucket_name}/{meta_key}")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Silver cleaning & Parquet generation to Backblaze B2."
    )
    parser.add_argument(
        "--run-date", required=True, help="Logical run date (YYYY-MM-DD)"
    )
    args = parser.parse_args()
    run_silver_pipeline(args.run_date)
    return 0


if __name__ == "__main__":
    sys.exit(main())
