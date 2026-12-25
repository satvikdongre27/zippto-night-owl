with n as (select customer_id, count(*) as k from orders where since_launch and is_night group by customer_id)
select count(*) as night_customers, count(*) filter (k >= 2) as repeat_customers, round(100.0 * avg((k >= 2)::int), 2) as repeat_rate_pct from n;
