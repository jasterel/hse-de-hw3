-- Независимый расчёт из ODS: скалярные подзапросы вместо GROUP BY + JOIN.
with expected as (
    select p.product_id, p.name, p.updated_at, p.price,
           (select h.price from {{ source('ods','product_history') }} h
            where h.product_id=p.product_id
            order by h.dbt_valid_from limit 1) as first_price,
           (select count(*) from {{ source('ods','product_history') }} h
            where h.product_id=p.product_id) as version_count
    from {{ source('ods','products') }} p
)
select coalesce(e.product_id, a.product_id) as product_id
from expected e
full outer join {{ ref('product_price') }} a using (product_id)
where e.product_id is null or a.product_id is null
   or (a.product_name, a.updated_at, a.current_price, a.first_price, a.version_count, a.price_delta, a.change_direction)
      is distinct from
      (e.name, e.updated_at, e.price, e.first_price, e.version_count, e.price-e.first_price,
       case when e.price>e.first_price then 'increased'
            when e.price<e.first_price then 'decreased' else 'unchanged' end)
   or e.first_price is null
