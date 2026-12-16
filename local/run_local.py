"""Reproduz o pipeline localmente em SQLite e gera resultados e gráficos.

Uso: python local/run_local.py data/mysqlsampledatabase.sql
"""
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "glue"))
from transforms import QUERIES  # noqa: E402

COLUMNS = {
    "customers": "customerNumber, customerName, contactLastName, contactFirstName, phone, "
    "addressLine1, addressLine2, city, state, postalCode, country, "
    "salesRepEmployeeNumber, creditLimit",
    "orders": "orderNumber, orderDate, requiredDate, shippedDate, status, comments, customerNumber",
    "orderdetails": "orderNumber, productCode, quantityOrdered, priceEach, orderLineNumber",
    "products": "productCode, productName, productLine, productScale, productVendor, "
    "productDescription, quantityInStock, buyPrice, MSRP",
    "productlines": "productLine, textDescription, htmlDescription, image",
}


def connect() -> sqlite3.Connection:
    """SQLite com as funções do Spark usadas no SQL e as tabelas de origem vazias."""
    db = sqlite3.connect(":memory:")
    db.create_function(
        "concat_ws", -1, lambda sep, *values: sep.join(v for v in values if v is not None)
    )
    db.create_function("sha2", 2, lambda value, _: hashlib.sha256(value.encode()).hexdigest())
    for table, columns in COLUMNS.items():
        db.execute(f"create table {table} ({columns})")
    return db


def load_dump(db: sqlite3.Connection, dump: Path) -> None:
    sql = dump.read_text(encoding="utf-8", errors="replace")
    for table in COLUMNS:
        pattern = rf"insert\s+into\s+`?{table}`?\s*(?:\([^)]*\))?\s*values\s*(.*?);\s*\n"
        blocks = re.findall(pattern, sql, re.S | re.I)
        if not blocks:
            raise SystemExit(f"Nenhum INSERT de {table} em {dump}")
        for block in blocks:
            db.execute(f"insert into {table} values " + block.replace("\\'", "''"))


def build_star_schema(db: sqlite3.Connection) -> None:
    for name, query in QUERIES.items():
        db.execute(f"create table {name} as {query}")


def run_query(db: sqlite3.Connection, name: str) -> list:
    return db.execute((ROOT / "sql" / f"{name}.sql").read_text()).fetchall()


def bar_chart(rows: list, title: str, filename: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [row[0] for row in rows][::-1]
    values = [row[1] / 1e6 for row in rows][::-1]
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(rows) + 1.2), facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    bars = ax.barh(labels, values, color="#2a78d6", height=0.65)
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=4, color="#52514e", fontsize=9)
    ax.set_title(title, loc="left", color="#0b0b0b", fontsize=12)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.spines["left"].set_color("#c3c2b7")
    ax.set_xticks([])
    ax.tick_params(length=0, labelcolor="#52514e")
    ax.margins(x=0.1)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "img" / filename, dpi=160)
    plt.close(fig)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    db = connect()
    load_dump(db, Path(sys.argv[1]))
    build_star_schema(db)

    for table in QUERIES:
        print(table, db.execute(f"select count(*) from {table}").fetchone()[0])
    source = db.execute("select round(sum(quantityOrdered * priceEach), 2) from orderdetails").fetchone()[0]
    fact = db.execute("select round(sum(orderAmount), 2) from fact_orders").fetchone()[0]
    print("total na origem", source, "| total no modelo", fact)

    countries = run_query(db, "sales_by_country")
    lines = run_query(db, "sales_by_product_line")
    print("países", len(countries), countries[:10])
    print("linhas", lines)
    print("status", db.execute("select status, round(sum(orderAmount), 2) from fact_orders group by 1").fetchall())
    print("período", db.execute("select min(orderDate), max(orderDate) from fact_orders").fetchone())
    bar_chart(countries[:10], "Vendas por país, top 10 (US$ milhões)", "sales_by_country.png")
    bar_chart(lines, "Vendas por linha de produto (US$ milhões)", "sales_by_product_line.png")


if __name__ == "__main__":
    main()
