
    

    create  table
      "lakehouse"."main"."dim_products__dbt_tmp"
  
    
    as (
      SELECT
    dbt_scd_id AS product_sk,
    product_id,
    title,
    category,
    brand,
    price,
    discount_percentage,
    dbt_valid_from,
    dbt_valid_to,
    CASE WHEN dbt_valid_to IS NULL THEN TRUE ELSE FALSE END AS is_current
FROM "lakehouse"."snapshots"."snap_products"
    );
    
  