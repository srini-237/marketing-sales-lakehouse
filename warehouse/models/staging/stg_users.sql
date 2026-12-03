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
    CAST('{{ var("run_date") }}' AS TIMESTAMP) AS updated_at
FROM read_parquet('s3://marketing-lakehouse.srini/silver/users/dt={{ var("run_date") }}/clean_users.parquet')
