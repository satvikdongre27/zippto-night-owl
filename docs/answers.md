# Answer table

Every answer was calculated in SQL (`python build.py`) and again separately in pandas (`python tests/recheck_pandas.py`). Both match.

| # | Question | Answer | Note | Query |
|---|---|---|---|---|
| 1 | Delivered orders after cleaning | **316,981** | All 16 weeks. | [q01.sql](../sql/questions/q01.sql) |
| 2 | Net GMV by city since launch | 1. Bengaluru ₹3,21,23,771.74<br>2. Mumbai ₹2,91,64,027.49<br>3. Gurugram ₹1,70,17,372.66<br>4. Hyderabad ₹1,68,15,852.52 | Refunds counted against the original order's date. | [q02.sql](../sql/questions/q02.sql) |
| 3 | Night share of orders since launch | **16.89%** | 29,343 of 1,73,726 orders. | [q03.sql](../sql/questions/q03.sql) |
| 4 | AOV since launch | Night **₹475.08**, day **₹575.30** | GMV / orders, before discounts. | [q04.sql](../sql/questions/q04.sql) |
| 5 | On-time % since launch | Night **80.31%**, day **66.58%** | The night promise is 15 minutes, the day promise is 10. See check_numbers.md. | [q05.sql](../sql/questions/q05.sql) |
| 6 | Contribution margin per order since launch | Night **-₹21.52**, day **+₹97.17** | Net revenue = 22% of (GMV - discount) + delivery fee, from cost_sheet.json. Refunds not deducted, because the brief's formula does not list them. | [q06.sql](../sql/questions/q06.sql) |
| 7 | City with the most negative night margin | **Hyderabad, -₹52.14** per night order | Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77. | [q07.sql](../sql/questions/q07.sql) |
| 8 | Night repeat rate | **85.72%** | 7,687 of 8,968 night customers. | [q08.sql](../sql/questions/q08.sql) |
| 9 | Refund rate since launch | Night **2.72%**, day **1.81%** | Refund takes the night or day label of its original order. | [q09.sql](../sql/questions/q09.sql) |
| 10 | Duplicate order rows removed | **3,702** | All repeated order_ids: 3,461 delivered, 101 cancelled, 123 refund rows, 17 test rows. | [q10.sql](../sql/questions/q10.sql) |
| 11 | Raw rows in UTC | **1,02,224** | All legacy_pos rows. Counted before cleaning. | [q11.sql](../sql/questions/q11.sql) |
| 12 | Night orders per assigned user | Free delivery **0.7467**, control **0.6501**, lift **+14.85%** | All 42,000 assigned users, including those with zero night orders. | [q12.sql](../sql/questions/q12.sql) |

## Queries

Tables come from `sql/01_clean.sql` and `sql/02_margin.sql`.

**Q1**
```sql
select count(*) as delivered_orders from orders;
```

**Q2**
```sql
select city, round(sum(gmv) - sum(refund_amount), 2) as net_gmv, rank() over (order by sum(gmv) - sum(refund_amount) desc) as city_rank
from orders where since_launch group by city order by city_rank;
```

**Q3**
```sql
select round(100.0 * avg(is_night::int), 2) as night_share_pct from orders where since_launch;
```

**Q4**
```sql
select is_night, round(sum(gmv) / count(*), 2) as aov from orders where since_launch group by is_night order by is_night desc;
```

**Q5**
```sql
select is_night, round(100.0 * avg(on_time::int), 2) as on_time_pct from orders where since_launch group by is_night order by is_night desc;
```

**Q6**
```sql
select is_night, count(*) as orders, round(avg(margin_before_store), 2) as margin_before_store,
  round((sum(margin_before_store) - case when is_night then (select sum(store_cost) from store_nights) else 0 end) / count(*), 2) as margin_per_order
from order_margin where since_launch group by is_night order by is_night desc;
```

**Q7**
```sql
with c as (select city, sum(store_cost) as store_cost from store_nights group by city)
select m.city, count(*) as night_orders, round(avg(margin_before_store), 2) as margin_before_store,
  round((sum(margin_before_store) - any_value(c.store_cost)) / count(*), 2) as margin_per_night_order
from order_margin m join c using (city) where since_launch and is_night group by m.city order by margin_per_night_order;
```

**Q8**
```sql
with n as (select customer_id, count(*) as k from orders where since_launch and is_night group by customer_id)
select count(*) as night_customers, count(*) filter (k >= 2) as repeat_customers, round(100.0 * avg((k >= 2)::int), 2) as repeat_rate_pct from n;
```

**Q9**
```sql
select is_night, round(100.0 * sum(refund_amount) / sum(gmv), 2) as refund_rate_pct from orders where since_launch group by is_night order by is_night desc;
```

**Q10**
```sql
select (select count(*) from std) - (select count(*) from dedup) as duplicate_rows_removed;
```

**Q11**
```sql
select count(*) as utc_rows from raw where created_at like '%Z';
```

**Q12**
```sql
with u as (select e.customer_id, e.experiment_group, count(o.order_id) as k
  from experiment e left join orders o on o.customer_id = e.customer_id and o.since_launch and o.is_night group by all),
g as (select experiment_group, count(*) as users, sum(k) as night_orders, avg(k) as per_user from u group by experiment_group)
select f.users as free_users, f.night_orders as free_orders, round(f.per_user, 4) as free_per_user,
  c.users as control_users, c.night_orders as control_orders, round(c.per_user, 4) as control_per_user,
  round(100.0 * (f.per_user / c.per_user - 1), 2) as lift_pct
from g f, g c where f.experiment_group = 'free_delivery' and c.experiment_group = 'control';
```
