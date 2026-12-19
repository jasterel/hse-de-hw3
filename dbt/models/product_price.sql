{{ config(materialized='incremental', unique_key='product_id',
          incremental_strategy='delete+insert',
          indexes=[{'columns': ['product_id'], 'unique': true}]) }}

with detail as (
    select
        p.product_id,
        p.name as product_name,
        p.product_id::text || ' — ' || p.name as product_label,
        p.updated_at,
        h.first_price,
        p.price as current_price,
        p.price - h.first_price as price_delta,
        h.version_count,
        case
            when p.price > h.first_price then 'increased'
            when p.price < h.first_price then 'decreased'
            else 'unchanged'
        end as change_direction
    from {{ source('ods', 'products') }} p
    join {{ ref('product_history_summary') }} h using (product_id)
)

select d.*, current_timestamp as refreshed_at
from detail d
{% if is_incremental() %}
left join {{ this }} old using (product_id)
-- Сравнение значений, а не времени запуска: повтор не перезаписывает строки.
where old.product_id is null
   or (d.product_name, d.updated_at, d.first_price, d.current_price, d.version_count)
      is distinct from
      (old.product_name, old.updated_at, old.first_price, old.current_price, old.version_count)
{% endif %}
