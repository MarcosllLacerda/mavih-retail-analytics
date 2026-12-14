select
    purchase_date,
    count(distinct order_id) as orders_with_items,
    count(*) as items,
    sum(price) as product_revenue,
    sum(freight) as freight
from {{ source('warehouse', 'sales_items') }}
where commercial
group by purchase_date
