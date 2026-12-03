
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select product_sk
from "lakehouse"."main"."fct_sales"
where product_sk is null



  
  
      
    ) dbt_internal_test