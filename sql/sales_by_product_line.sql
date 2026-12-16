select p.productLine,
       round(sum(f.orderAmount), 2) as total_sales,
       round(sum(f.orderAmount - f.quantityOrdered * f.buyPrice), 2) as gross_margin
from fact_orders f
join dim_products p on f.productCode = p.productCode
group by p.productLine
order by total_sales desc
