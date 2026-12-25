select is_night, round(100.0 * sum(refund_amount) / sum(gmv), 2) as refund_rate_pct from orders where since_launch group by is_night order by is_night desc;
