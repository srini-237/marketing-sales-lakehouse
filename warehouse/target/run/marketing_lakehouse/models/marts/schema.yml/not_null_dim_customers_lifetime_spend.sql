
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select lifetime_spend
from "lakehouse"."main"."dim_customers"
where lifetime_spend is null



  
  
      
    ) dbt_internal_test