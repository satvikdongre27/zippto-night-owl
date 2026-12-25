select city, round(sum(gmv) - sum(refund_amount), 2) as net_gmv, rank() over (order by sum(gmv) - sum(refund_amount) desc) as city_rank
from orders where since_launch group by city order by city_rank;
