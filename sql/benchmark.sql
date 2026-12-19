\pset pager off
\echo 'Scaled history: copies of the final ODS sample'
-- Отдельная временная таблица, 200 000 строк при исходных четырёх версиях.
-- В данных дашборда эти строки никогда не появляются.
create temporary table bench_history as
select h.product_id + g.i*10 as product_id, h.price, h.dbt_valid_from
from ods.product_history h
cross join generate_series(0,49999) as g(i);
analyze bench_history;
select count(*) as benchmark_rows from bench_history;

\echo 'BEFORE: no index'
explain (analyze, buffers)
select product_id, (array_agg(price order by dbt_valid_from))[1] as first_price,
       count(*) as version_count
from bench_history where product_id=250001 group by product_id;

create temporary table before_result as
select product_id, (array_agg(price order by dbt_valid_from))[1] as first_price,
       count(*) as version_count
from bench_history where product_id=250001 group by product_id;

create index bench_history_product_time on bench_history(product_id,dbt_valid_from);
analyze bench_history;
\echo 'AFTER: index on (product_id,dbt_valid_from)'
explain (analyze, buffers)
select product_id, (array_agg(price order by dbt_valid_from))[1] as first_price,
       count(*) as version_count
from bench_history where product_id=250001 group by product_id;

create temporary table after_result as
select product_id, (array_agg(price order by dbt_valid_from))[1] as first_price,
       count(*) as version_count
from bench_history where product_id=250001 group by product_id;

select * from after_result;
do $$
begin
    if exists (
        (select * from before_result except all select * from after_result)
        union all
        (select * from after_result except all select * from before_result)
    ) or not exists (select 1 from after_result) then
        raise exception 'Different or empty benchmark result';
    end if;
end $$;
\echo 'PASS: results before/after are identical'
