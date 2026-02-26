import tempfile
import unittest
from pathlib import Path

from supplier_customer_inventory.inventory import InventoryDB


class InventoryDBTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_file = Path(self.temp_dir.name) / "test_inventory.db"
        self.db = InventoryDB(str(self.db_file))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_in_and_out_movements_update_stock(self):
        self.db.add_movement("螺丝", 100, 0.2, "IN", "SUPPLIER", "五金供应商")
        self.db.add_movement("螺丝", 40, 0.4, "OUT", "CUSTOMER", "装修公司")

        stock = dict(self.db.get_stock())
        self.assertEqual(stock["螺丝"], 60)

    def test_prevent_out_over_stock(self):
        self.db.add_movement("电机", 5, 50, "IN", "SUPPLIER", "电机厂")

        with self.assertRaises(ValueError):
            self.db.add_movement("电机", 6, 70, "OUT", "CUSTOMER", "客户A")

    def test_history_filter(self):
        self.db.add_movement("轴承", 10, 5, "IN", "SUPPLIER", "供应商A")
        self.db.add_movement("轴承", 3, 8, "OUT", "CUSTOMER", "客户A")
        self.db.add_movement("齿轮", 5, 12, "IN", "SUPPLIER", "供应商B")
        self.db.add_movement("齿轮", 2, 15, "OUT", "CUSTOMER", "客户A")

        records = self.db.get_movements(item_name="轴承")
        self.assertEqual(len(records), 2)

        partner_records = self.db.get_movements(partner_name="客户A")
        self.assertEqual(len(partner_records), 2)


if __name__ == "__main__":
    unittest.main()
