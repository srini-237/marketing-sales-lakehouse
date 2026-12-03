
    

    create  table
      "lakehouse"."main"."fct_sales__dbt_tmp"
  
    
    as (
      SELECT
    c.order_id,
    c.product_id,
    p.product_sk,
    c.user_id,
    c.transaction_date,
    c.quantity,
    c.unit_price,
    c.discount_percentage,
    c.gross_amount,
    c.net_amount
FROM "lakehouse"."main"."stg_carts" c
LEFT JOIN "lakehouse"."main"."dim_products" p
    ON c.product_id = p.product_id
    AND CAST(c.transaction_date AS TIMESTAMP) >= p.dbt_valid_from
    AND (CAST(c.transaction_date AS TIMESTAMP) < p.dbt_valid_to OR p.dbt_valid_to IS NULL)
    );
    
  