import duckdb

con = duckdb.connect("warehouse/lakehouse.duckdb", read_only=True)

print("=== 1. Daily Sales & Net Revenue ===")
for r in con.execute("""
    SELECT transaction_date, COUNT(DISTINCT order_id) AS orders, ROUND(SUM(net_amount), 2) AS net_revenue
    FROM fct_sales
    GROUP BY 1 ORDER BY 1
""").fetchall():
    print(r)

print("\n=== 2. Product 10 Price Drift Impact (SCD2 Join) ===")
for r in con.execute("""
    SELECT p.price, COUNT(DISTINCT f.transaction_date) AS active_days, SUM(f.quantity) AS units_sold, ROUND(SUM(f.net_amount), 2) AS total_rev
    FROM fct_sales f
    JOIN dim_products p ON f.product_sk = p.product_sk
    WHERE f.product_id = 10
    GROUP BY 1 ORDER BY 1
""").fetchall():
    print(r)

print("\n=== 3. Top 5 Customers by Lifetime Spend ===")
for r in con.execute("""
    SELECT user_id, ROUND(lifetime_spend, 2) AS lifetime_spend
    FROM dim_customers
    ORDER BY lifetime_spend DESC LIMIT 5
""").fetchall():
    print(r)
