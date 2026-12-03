SELECT
    order_id,
    product_id,
    net_amount
FROM {{ ref('fct_sales') }}
WHERE net_amount < 0 OR gross_amount < net_amount
