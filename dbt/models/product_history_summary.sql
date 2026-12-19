{{ config(materialized='view') }}

-- Сначала агрегируем историю до одной строки на товар.
select
    product_id,
    (array_agg(price order by dbt_valid_from))[1] as first_price,
    count(*) as version_count
from {{ source('ods', 'product_history') }}
group by product_id
