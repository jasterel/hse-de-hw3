\pset pager off
-- Те же метрики, что на дашборде, без фильтра и при выборе increased.
select 'all' as filter, count(*) as products, round(avg(current_price),2) as avg_price,
       sum(case when price_delta<>0 then 1 else 0 end) as changed_count
from dm.product_price
union all
select 'increased', count(*), round(avg(current_price),2),
       sum(case when price_delta<>0 then 1 else 0 end)
from dm.product_price where change_direction='increased';

-- Независимая сверка с ODS при том же бизнес-фильтре.
with first_price as (
    select distinct on (product_id) product_id,price
    from ods.product_history
    order by product_id,dbt_valid_from
)
select count(*) as products, round(avg(p.price),2) as avg_price,
       count(*) as changed_count
from ods.products p join first_price f using (product_id)
where p.price > f.price;
