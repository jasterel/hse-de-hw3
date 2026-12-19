\pset pager off
select table_schema,table_name,table_type
from information_schema.tables
where table_schema='dm'
order by table_name;

select * from dm.product_price order by product_id;

select count(*) as products,
       count(distinct product_id) as unique_keys,
       round(avg(current_price),2) as avg_current_price,
       count(*) filter (where price_delta<>0) as changed_products,
       sum(version_count) as versions
from dm.product_price;

select change_direction, count(*) as products, round(avg(current_price),2) as avg_price,
       sum(version_count) as versions
from dm.product_price group by change_direction order by change_direction;
