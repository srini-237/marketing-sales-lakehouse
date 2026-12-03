
    

    create  table
      "lakehouse"."main"."dim_customers__dbt_tmp"
  
    
    as (
      WITH current_users AS (
    SELECT * FROM "lakehouse"."snapshots"."snap_customers"
    WHERE dbt_valid_to IS NULL
),
user_spend AS (
    SELECT
        user_id,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(net_amount), 2) AS lifetime_spend
    FROM "lakehouse"."main"."stg_carts"
    GROUP BY user_id
)
SELECT
    u.user_id,
    u.first_name,
    u.last_name,
    u.email,
    u.age,
    CASE WHEN u.age < 18 THEN 'Under 18' ELSE 'Adult' END AS age_group,
    u.gender,
    u.city,
    u.state,
    COALESCE(s.total_orders, 0) AS total_orders,
    COALESCE(s.lifetime_spend, 0.0) AS lifetime_spend,
    CASE
        WHEN COALESCE(s.lifetime_spend, 0.0) >= 1000 THEN 'Gold'
        WHEN COALESCE(s.lifetime_spend, 0.0) >= 300 THEN 'Silver'
        ELSE 'Bronze'
    END AS customer_tier
FROM current_users u
LEFT JOIN user_spend s ON u.user_id = s.user_id
    );
    
  