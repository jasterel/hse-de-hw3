select * from {{ ref('product_price') }}
where current_price <= 0 or first_price <= 0 or version_count < 1
