-- В ODS у каждого актуального товара должна быть ровно одна актуальная версия.
with active as (
    select product_id, count(*) as n, min(price) as price, min(name) as name
    from {{ source('ods','product_history') }}
    where dbt_valid_to is null
    group by product_id
)
select coalesce(p.product_id, h.product_id) as product_id
from {{ source('ods','products') }} p
full outer join active h using (product_id)
where p.product_id is null or h.product_id is null or h.n<>1
   or p.price is distinct from h.price or p.name is distinct from h.name
