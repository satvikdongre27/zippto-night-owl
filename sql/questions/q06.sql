select is_night, count(*) as orders, round(avg(margin_before_store), 2) as margin_before_store,
  round((sum(margin_before_store) - case when is_night then (select sum(store_cost) from store_nights) else 0 end) / count(*), 2) as margin_per_order
from order_margin where since_launch group by is_night order by is_night desc;
