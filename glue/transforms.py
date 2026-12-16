"""SQL do modelo estrela.

Fica separado do job para que o mesmo SQL rode no Spark (AWS Glue) e em
SQLite (execução local e testes).
"""


def location_key(alias: str) -> str:
    """Chave da localidade. Código postal sozinho não identifica uma cidade."""
    parts = ", ".join(
        f"coalesce({alias}.{column}, '')"
        for column in ("country", "state", "city", "postalCode")
    )
    return f"sha2(concat_ws('|', {parts}), 256)"


# Ordem de criação das tabelas -> consulta
QUERIES = {
    "dim_customers": """
        select customerNumber, customerName, contactLastName, contactFirstName,
               phone, addressLine1, addressLine2, creditLimit
        from customers
    """,
    "dim_products": """
        select p.productCode, p.productName, p.productLine, p.productScale,
               p.productVendor, p.productDescription,
               l.textDescription as productLineDescription
        from products p
        left join productlines l on p.productLine = l.productLine
    """,
    "dim_locations": f"""
        select distinct {location_key('c')} as locationKey,
               c.postalCode, c.city, c.state, c.country
        from customers c
    """,
    # Grão: uma linha por item de pedido
    "fact_orders": f"""
        select o.orderNumber, d.orderLineNumber, o.customerNumber,
               {location_key('c')} as locationKey,
               d.productCode, o.orderDate, o.requiredDate, o.shippedDate,
               o.status, o.comments, d.quantityOrdered, d.priceEach,
               d.quantityOrdered * d.priceEach as orderAmount,
               p.buyPrice, p.MSRP
        from orders o
        join orderdetails d on o.orderNumber = d.orderNumber
        join customers c on o.customerNumber = c.customerNumber
        join products p on d.productCode = p.productCode
    """,
}

SOURCE_TABLES = ("customers", "orders", "orderdetails", "products", "productlines")
