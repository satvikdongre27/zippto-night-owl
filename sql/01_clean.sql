-- Builds clean tables. Run through build.py. {RAW} is the folder holding the CSV files.
create or replace table raw as
select row_number() over () as raw_row, * from read_csv('{RAW}/orders.csv', all_varchar = true);
create or replace table stores as select * from read_csv('{RAW}/stores.csv');
create or replace table customers as select * from read_csv('{RAW}/customers.csv');
create or replace table experiment as select * from read_csv('{RAW}/experiment_assignment.csv');
create or replace table rider_cost as select * from read_csv('{RAW}/cost_rider_by_hour.csv');
create or replace table cost as select * from read_json('{RAW}/cost_sheet.json');

-- 1. City spellings fixed, UTC rows moved to IST, types set
create or replace table std as
select raw_row, order_id, customer_id, store_id, rider_id,
  case lower(trim(city))
    when 'bombay' then 'Mumbai'       when 'mumbai' then 'Mumbai'
    when 'bangalore' then 'Bengaluru' when 'blr' then 'Bengaluru' when 'bengaluru' then 'Bengaluru'
    when 'gurgaon' then 'Gurugram'    when 'gurugram' then 'Gurugram'
    when 'hyd' then 'Hyderabad'       when 'hyderabad' then 'Hyderabad'
  end as city,
  case when created_at like '%Z'      -- legacy_pos rows are in UTC
    then strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + interval 330 minute
    else created_at::timestamp end as placed_ist,
  source_system, status, promo_code,
  gmv::double as gmv, discount::double as discount, delivery_fee::double as delivery_fee,
  promised_minutes::int as promised_minutes, delivered_minutes::double as delivered_minutes,
  is_test = 'True' as is_test
from raw;

-- 2. One row per order_id (refund rows have their own id, ending in -R)
create or replace table dedup as
select * from std qualify row_number() over (partition by order_id order by raw_row) = 1;

-- 3. Refunds, linked back to the original order
create or replace table refunds as
select regexp_replace(order_id, '-R$', '') as order_id, -gmv as refund_amount, placed_ist as refund_time
from dedup where status = 'REFUNDED' and not is_test;

-- 4. Clean delivered orders. A refund takes the night/day label of its original order.
create or replace table orders as
select d.* exclude (is_test, status),
  d.placed_ist::date as order_date, hour(d.placed_ist) as order_hour,
  hour(d.placed_ist) < 4 as is_night,
  d.placed_ist >= timestamp '2026-09-28 00:00:00' as since_launch,
  d.delivered_minutes <= d.promised_minutes as on_time,
  coalesce(r.refund_amount, 0) as refund_amount
from dedup d left join refunds r using (order_id)
where d.status = 'DELIVERED' and not d.is_test;
