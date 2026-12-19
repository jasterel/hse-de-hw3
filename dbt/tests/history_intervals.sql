select a.product_id
from {{ source('ods','product_history') }} a
join {{ source('ods','product_history') }} b on a.product_id=b.product_id
 and a.dbt_valid_from<b.dbt_valid_from
where b.dbt_valid_from<coalesce(a.dbt_valid_to, 'infinity'::timestamp)
