
      
    

    create  table
      "lakehouse"."snapshots"."snap_products"
  
    
    as (
      
    

    select *,
        md5(coalesce(cast(product_id as varchar ), '')
         || '|' || coalesce(cast(updated_at as varchar ), '')
        ) as dbt_scd_id,
        updated_at as dbt_updated_at,
        updated_at as dbt_valid_from,
        
  
  coalesce(nullif(updated_at, updated_at), null)
  as dbt_valid_to
from (
        



SELECT * FROM "lakehouse"."main"."stg_products"

    ) sbq



    );
    
  
  