
  
  create view "lakehouse"."main"."stg_users__dbt_tmp" as (
    SELECT
    CAST(user_id AS INTEGER) AS user_id,
    TRIM(first_name) AS first_name,
    TRIM(last_name) AS last_name,
    LOWER(TRIM(email)) AS email,
    CAST(age AS INTEGER) AS age,
    gender,
    city,
    state,
    CAST(is_active_cohort AS BOOLEAN) AS is_active_cohort,
    CAST('2026-12-02' AS TIMESTAMP) AS updated_at
FROM read_parquet('s3://marketing-lakehouse.srini/silver/users/dt=2026-12-02/clean_users.parquet')
  );
