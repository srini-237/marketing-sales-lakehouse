from transformation.cleaner import validate_and_quarantine_carts
from transformation.expander import expand_products, expand_users


def test_expand_users_cohort_and_determinism():
    raw = [
        {
            "firstName": "A",
            "lastName": "B",
            "age": 25,
            "gender": "male",
            "address": {"city": "Chennai", "state": "TN"},
        },
        {
            "firstName": "C",
            "lastName": "D",
            "age": 30,
            "gender": "female",
            "address": {"city": "Madurai", "state": "TN"},
        },
    ]
    run1 = expand_users(raw, total_users=2500, inactive_ratio=0.10)
    run2 = expand_users(raw, total_users=2500, inactive_ratio=0.10)

    assert len(run1) == 2500
    assert sum(1 for u in run1 if not u["is_active_cohort"]) == 250
    assert run1 == run2


def test_expand_products_day7_price_drift():
    raw = [
        {
            "id": 1,
            "title": "Cable",
            "category": "tech",
            "brand": "X",
            "price": 100.0,
            "discountPercentage": 0.0,
        },
        {
            "id": 10,
            "title": "Mouse",
            "category": "tech",
            "brand": "X",
            "price": 100.0,
            "discountPercentage": 5.0,
        },
    ]
    before = {
        p["product_id"]: p["price"] for p in expand_products(raw, run_date="2026-12-07")
    }
    after = {
        p["product_id"]: p["price"] for p in expand_products(raw, run_date="2026-12-08")
    }

    assert before == {1: 100.0, 10: 100.0}
    assert after == {1: 100.0, 10: 110.0}


def test_order_level_quarantine_cascade():
    carts = [
        {
            "order_id": "2026-12-02_0001",
            "user_id": 1,
            "transaction_date": "2026-12-02",
            "products": [
                {
                    "product_id": 10,
                    "quantity": 2,
                    "unit_price": 50.0,
                    "discount_percentage": 10.0,
                }
            ],
        },
        {
            "order_id": "2026-12-02_0002",
            "user_id": 1,
            "transaction_date": "2026-12-02",
            "products": [
                {
                    "product_id": 10,
                    "quantity": 1,
                    "unit_price": 50.0,
                    "discount_percentage": 0.0,
                },
                {
                    "product_id": 999,
                    "quantity": 1,
                    "unit_price": 20.0,
                    "discount_percentage": 0.0,
                },
            ],
        },
        {
            "order_id": "2026-12-02_0003",
            "user_id": 999,
            "transaction_date": "2026-12-02",
            "products": [
                {
                    "product_id": 10,
                    "quantity": 1,
                    "unit_price": 50.0,
                    "discount_percentage": 0.0,
                }
            ],
        },
    ]
    valid_items, valid_count, quarantined = validate_and_quarantine_carts(
        carts,
        valid_user_ids={1},
        valid_product_ids={10},
        run_date="2026-12-02",
        upload_to_b2=False,
    )

    assert valid_count == 1
    assert len(valid_items) == 1
    assert valid_items[0]["order_id"] == "2026-12-02_0001"
    assert len(quarantined) == 2
