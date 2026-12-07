import csv
import os
import tempfile
import unittest

from ToolInventory.core import csv_exporter


class TestCsvExporter(unittest.TestCase):
    def test_status_of(self):
        self.assertEqual(csv_exporter.status_of(-1, 1), csv_exporter.STATUS_UNSTOCKED)
        self.assertEqual(csv_exporter.status_of(0, 1), csv_exporter.STATUS_LOW)
        self.assertEqual(csv_exporter.status_of(1, 1), csv_exporter.STATUS_OK)
        self.assertEqual(csv_exporter.status_of(0, 0), csv_exporter.STATUS_OK)

    def test_build_rows_and_export_csv(self):
        tools = [
            {"id": "g-1", "product_id": "P-1", "name": "Endmill", "type": "flat", "diameter_mm": 6.0},
            {"id": "g-2", "product_id": "P-2", "name": "Drill", "type": "drill", "diameter_mm": None},
        ]
        inv = {"tools": {"g-1": {"on_hand": 0, "min_stock": 2}}}
        rows = csv_exporter.build_rows(tools, inv, default_min_stock=1)
        self.assertEqual(rows[0]["status"], csv_exporter.STATUS_LOW)
        self.assertEqual(rows[1]["on_hand"], csv_exporter.UNSTOCKED)
        self.assertEqual(rows[1]["status"], csv_exporter.STATUS_UNSTOCKED)

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.csv")
            csv_exporter.export_csv(out, rows, "2026-12-07T08:00:00Z")
            with open(out, "r", encoding="utf-8", newline="") as f:
                reader = list(csv.DictReader(f))
            self.assertEqual(len(reader), 2)
            self.assertEqual(reader[0]["tool_id"], "g-1")
            self.assertEqual(reader[1]["diameter_mm"], "")

    def test_export_csv_includes_product_id_and_neutralizes_formulas(self):
        tools = [{"id": "g-1", "product_id": "P-1", "name": "=CMD()", "type": "+flat", "diameter_mm": 6.0}]
        rows = csv_exporter.build_rows(tools, {"tools": {}}, default_min_stock=1)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.csv")
            csv_exporter.export_csv(out, rows, "")
            with open(out, "r", encoding="utf-8", newline="") as f:
                reader = list(csv.DictReader(f))
            self.assertEqual(reader[0]["product_id"], "P-1")
            self.assertEqual(reader[0]["name"], "'=CMD()")
            self.assertEqual(reader[0]["type"], "'+flat")


if __name__ == "__main__":
    unittest.main()
