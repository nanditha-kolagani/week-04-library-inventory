import tempfile
import unittest
from pathlib import Path
from repository import InventoryRepository, InsufficientStockError


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "test_inventory.db"
        self.repo = InventoryRepository(self.db)
        self.repo.seed()

    def tearDown(self):
        self.temp.cleanup()

    def test_seed_and_crud(self):
        self.assertEqual(len(self.repo.list_products()), 5)
        self.repo.create_product("P200", "Marker", 25, 12)
        self.repo.update_product("P200", "Permanent Marker", 30)
        self.assertEqual(self.repo.get_product("P200")["name"], "Permanent Marker")
        self.repo.delete_product("P200")
        self.assertNotIn("P200", [p["product_id"] for p in self.repo.list_products()])
        self.assertEqual(self.repo.get_product("P200")["active"], 0)

    def test_sale_and_audit(self):
        before = self.repo.get_product("P101")["quantity"]
        self.repo.sell("P101", 3, "counter sale")
        self.assertEqual(self.repo.get_product("P101")["quantity"], before - 3)
        movement = self.repo.get_movements()[-1]
        self.assertEqual((movement["movement_type"], movement["quantity"]), ("SALE", 3))

    def test_insufficient_stock_changes_neither_table(self):
        product_before = self.repo.get_product("P104")
        movements_before = self.repo.get_movements()
        with self.assertRaises(InsufficientStockError):
            self.repo.sell("P104", 999, "must fail")
        self.assertEqual(self.repo.get_product("P104"), product_before)
        self.assertEqual(self.repo.get_movements(), movements_before)

    def test_duplicate_id_fails(self):
        with self.assertRaises(Exception):
            self.repo.create_product("P101", "Duplicate", 1, 1)

    def test_report_includes_products_without_sales(self):
        self.repo.sell("P101", 2)
        report = {r["product_id"]: r["total_sold"] for r in self.repo.sales_totals()}
        self.assertEqual(report["P101"], 2)
        self.assertEqual(report["P102"], 0)

    def test_database_persists_after_repository_restart(self):
        self.repo.sell("P102", 4)
        reopened = InventoryRepository(self.db)
        self.assertEqual(reopened.get_product("P102")["quantity"], 96)
        self.assertEqual(reopened.sales_totals()[1]["total_sold"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
