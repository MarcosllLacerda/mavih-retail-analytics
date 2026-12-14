select
    order_id,
    state,
    purchase_date,
    delivery_days,
    delay_days,
    score,
    delay_days > 0 as late
from {{ source('warehouse', 'order_service') }}
where commercial and status = 'delivered'
