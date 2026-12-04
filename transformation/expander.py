import random
from typing import Any

from config.settings import settings


def expand_users(
    raw_users: list[dict[str, Any]],
    total_users: int | None = None,
    inactive_ratio: float | None = None,
) -> list[dict[str, Any]]:
    """Deterministically expand base users to 2,500 users with a 10% zero-order cohort."""
    target_total = (
        total_users if total_users is not None else settings.synthetic_user_count
    )
    ratio = (
        inactive_ratio if inactive_ratio is not None else settings.inactive_user_ratio
    )
    active_cutoff = int(target_total * (1.0 - ratio))

    expanded: list[dict[str, Any]] = []
    for new_id in range(1, target_total + 1):
        base = raw_users[(new_id - 1) % len(raw_users)]
        address = base.get("address") or {}
        expanded.append(
            {
                "user_id": new_id,
                "first_name": base.get("firstName", f"User{new_id}"),
                "last_name": base.get("lastName", "Synthetic"),
                "email": f"user{new_id}@example.com",
                "age": base.get("age", 25),
                "gender": base.get("gender", "unknown"),
                "city": address.get("city", "Unknown"),
                "state": address.get("state", "Unknown"),
                "is_active_cohort": new_id <= active_cutoff,
            }
        )
    return expanded


def expand_products(
    raw_products: list[dict[str, Any]],
    run_date: str,
    drift_start_date: str = "2026-12-08",
) -> list[dict[str, Any]]:
    """Standardize products and apply a deterministic +10% price drift from Day 7 onwards."""
    apply_drift = run_date >= drift_start_date
    catalog: list[dict[str, Any]] = []

    for item in raw_products:
        pid = int(item["id"])
        price = float(item["price"])
        if apply_drift and pid % 10 == 0:
            price = round(price * 1.10, 2)

        catalog.append(
            {
                "product_id": pid,
                "title": item["title"],
                "category": item.get("category", "uncategorized"),
                "brand": item.get("brand") or "Generic",
                "price": price,
                "discount_percentage": float(item.get("discountPercentage", 0.0)),
            }
        )
    return catalog


def generate_daily_carts(
    users: list[dict[str, Any]],
    products: list[dict[str, Any]],
    run_date: str,
    target_orders: int | None = None,
) -> list[dict[str, Any]]:
    """Generate 5,000 deterministic daily orders exclusively for the active 90% user cohort."""
    order_count = (
        target_orders if target_orders is not None else settings.daily_target_records
    )
    rng = random.Random(f"orders-{run_date}")
    active_user_ids = [u["user_id"] for u in users if u["is_active_cohort"]]

    carts: list[dict[str, Any]] = []
    for idx in range(1, order_count + 1):
        chosen_products = rng.sample(products, k=rng.randint(1, 5))
        line_items = [
            {
                "product_id": prod["product_id"],
                "quantity": rng.randint(1, 3),
                "unit_price": prod["price"],
                "discount_percentage": prod["discount_percentage"],
            }
            for prod in chosen_products
        ]
        carts.append(
            {
                "order_id": f"{run_date}_{idx:04d}",
                "user_id": rng.choice(active_user_ids),
                "transaction_date": run_date,
                "products": line_items,
            }
        )
    return carts
