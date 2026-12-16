"""Testes do modelo estrela com dados mínimos. Uso: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local"))
from run_local import build_star_schema, connect, run_query  # noqa: E402


class StarSchemaTest(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        run = self.db.execute
        # Duas cidades com o mesmo código postal e uma sem código postal
        for number, city, postal in ((1, "Newark", "94019"), (2, "Burbank", "94019"), (3, "Cork", None)):
            run(
                "insert into customers (customerNumber, city, postalCode, country) values (?, ?, ?, 'X')",
                (number, city, postal),
            )
            run("insert into orders (orderNumber, customerNumber) values (?, ?)", (number, number))
            run(
                "insert into orderdetails (orderNumber, productCode, quantityOrdered, priceEach, orderLineNumber) "
                "values (?, 'P1', 2, 10, 1)",
                (number,),
            )
        run("insert into products (productCode, productLine, buyPrice) values ('P1', 'Cars', 4)")
        run("insert into productlines (productLine) values ('Cars')")
        build_star_schema(self.db)

    def test_location_key_is_unique(self):
        total, distinct = self.db.execute(
            "select count(*), count(distinct locationKey) from dim_locations"
        ).fetchone()
        self.assertEqual(total, distinct)

    def test_shared_or_missing_postal_code_keeps_totals(self):
        self.assertEqual(run_query(self.db, "sales_by_country"), [("X", 60)])

    def test_gross_margin(self):
        self.assertEqual(run_query(self.db, "sales_by_product_line"), [("Cars", 60, 36)])


if __name__ == "__main__":
    unittest.main()
