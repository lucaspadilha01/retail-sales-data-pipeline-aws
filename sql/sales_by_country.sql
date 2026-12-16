select l.country, round(sum(f.orderAmount), 2) as total_sales
from fact_orders f
join dim_locations l on f.locationKey = l.locationKey
group by l.country
order by total_sales desc
