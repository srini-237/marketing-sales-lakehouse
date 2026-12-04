SELECT
    CAST(product_id AS INTEGER) AS product_id,
    TRIM(title) AS title,
    TRIM(category) AS category,
    TRIM(brand) AS brand,
    CAST(price AS DOUBLE) AS price,
    CAST(discount_percentage AS DOUBLE) AS discount_percentage,
    CAST('{{ var("run_date") }}' AS TIMESTAMP) AS updated_at
FROM read_parquet({{ silver_path('products', 'clean_products.parquet') }})
