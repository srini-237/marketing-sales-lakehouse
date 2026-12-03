
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  SELECT
    order_id,
    product_id,
    net_amount
FROM "lakehouse"."main"."fct_sales"
WHERE net_amount < 0 OR gross_amount < net_amount
  
  
      
    ) dbt_internal_test