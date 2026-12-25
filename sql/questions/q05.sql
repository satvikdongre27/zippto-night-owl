select is_night, round(100.0 * avg(on_time::int), 2) as on_time_pct from orders where since_launch group by is_night order by is_night desc;
