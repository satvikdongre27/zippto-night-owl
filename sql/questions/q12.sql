with u as (select e.customer_id, e.experiment_group, count(o.order_id) as k
  from experiment e left join orders o on o.customer_id = e.customer_id and o.since_launch and o.is_night group by all),
g as (select experiment_group, count(*) as users, sum(k) as night_orders, avg(k) as per_user from u group by experiment_group)
select f.users as free_users, f.night_orders as free_orders, round(f.per_user, 4) as free_per_user,
  c.users as control_users, c.night_orders as control_orders, round(c.per_user, 4) as control_per_user,
  round(100.0 * (f.per_user / c.per_user - 1), 2) as lift_pct
from g f, g c where f.experiment_group = 'free_delivery' and c.experiment_group = 'control';
