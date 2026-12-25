with c as (select city, sum(store_cost) as store_cost from store_nights group by city)
select m.city, count(*) as night_orders, round(avg(margin_before_store), 2) as margin_before_store,
  round((sum(margin_before_store) - any_value(c.store_cost)) / count(*), 2) as margin_per_night_order
from order_margin m join c using (city) where since_launch and is_night group by m.city order by margin_per_night_order;
