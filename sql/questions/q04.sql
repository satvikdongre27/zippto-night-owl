select is_night, round(sum(gmv) / count(*), 2) as aov from orders where since_launch group by is_night order by is_night desc;
