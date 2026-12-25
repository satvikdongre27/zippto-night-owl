-- Net revenue = 22% of (GMV - discount) + delivery fee   (cost_sheet.json)
create or replace table order_margin as
select o.*,
  c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee as net_revenue,
  rc.rider_cost_per_order as rider_cost,
  c.packaging_cost_per_order as packaging_cost,
  c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee
    - rc.rider_cost_per_order - c.packaging_cost_per_order as margin_before_store
from orders o join rider_cost rc on rc.hour = o.order_hour cross join cost c;

-- Every night-enabled store x every night since launch, INCLUDING nights with no orders
create or replace table store_nights as
select s.store_id, s.city, n.night::date as night_date,
  c.night_store_cost_per_store_per_night_inr as store_cost,
  (select count(*) from orders o where o.store_id = s.store_id and o.is_night and o.order_date = n.night::date) as night_orders
from stores s
cross join (select unnest(generate_series(date '2026-09-28', (select max(order_date) from orders), interval 1 day)) as night) n
cross join cost c
where s.night_enabled;
