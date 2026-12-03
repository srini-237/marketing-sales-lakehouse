
  
  create view "lakehouse"."main"."stg_carts__dbt_tmp" as (
    SELECT
    order_id,
    CAST(user_id AS INTEGER) AS user_id,
    CAST(transaction_date AS DATE) AS transaction_date,
    CAST(product_id AS INTEGER) AS product_id,
    CAST(quantity AS INTEGER) AS quantity,
    CAST(unit_price AS DOUBLE) AS unit_price,
    CAST(discount_percentage AS DOUBLE) AS discount_percentage,
    ROUND(quantity * unit_price, 2) AS gross_amount,
    ROUND(quantity * unit_price * (1.0 - discount_percentage / 100.0), 2) AS net_amount
FROM read_parquet('s3://marketing-lakehouse.srini/silver/carts/dt=2026-12-02/clean_carts.parquet')
  );
