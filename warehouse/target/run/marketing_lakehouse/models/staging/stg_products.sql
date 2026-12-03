
  
  create view "lakehouse"."main"."stg_products__dbt_tmp" as (
    SELECT
    CAST(product_id AS INTEGER) AS product_id,
    TRIM(title) AS title,
    TRIM(category) AS category,
    TRIM(brand) AS brand,
    CAST(price AS DOUBLE) AS price,
    CAST(discount_percentage AS DOUBLE) AS discount_percentage,
    CAST('2026-12-02' AS TIMESTAMP) AS updated_at
FROM read_parquet('s3://marketing-lakehouse.srini/silver/products/dt=2026-12-02/clean_products.parquet')
  );
