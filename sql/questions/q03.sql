select round(100.0 * avg(is_night::int), 2) as night_share_pct from orders where since_launch;
