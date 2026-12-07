import json
import os
import tempfile
import unittest

from ToolInventory.core import library_reader


class TestLibraryReader(unittest.TestCase):
    def test_parse_mm_and_inch_tools(self):
        raw = [
            {
                "guid": "g-1",
                "product-id": "EM-10",
                "description": "10mm 4F Endmill",
                "type": "flat end mill",
                "unit": "millimeters",
                "geometry": {"DC": 10, "NOF": 4},
            },
            {
                "guid": "g-2",
                "product-id": "EM-025",
                "description": "1/4in Endmill",
                "type": "flat end mill",
                "unit": "inches",
                "geometry": {"DC": 0.25, "NOF": 3},
            },
            "not-a-dict",
            {"description": "missing both keys"},
        ]
        tools, skipped = library_reader.parse_tools(raw)
        self.assertEqual(skipped, 2)
        self.assertEqual(len(tools), 2)
        self.assertEqual(tools[0]["id"], "g-1")
        self.assertEqual(tools[0]["diameter_mm"], 10)
        self.assertEqual(tools[0]["flutes"], 4)
        self.assertEqual(tools[1]["diameter_mm"], 6.35)

    def test_read_library_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "lib.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"data": [{"product-id": "P1", "geometry": {"DC": 6}}]}, f)
            tools, skipped = library_reader.read_library(p)
            self.assertEqual(skipped, 0)
            self.assertEqual(tools[0]["id"], "P1")
            self.assertEqual(tools[0]["name"], "P1")

    @unittest.expectedFailure
    def test_case_insensitive_inch_and_bool_diameter_ignored(self):
        raw = [
            {
                "guid": "g-in",
                "unit": "Inches",
                "geometry": {"DC": 0.5},
            },
            {
                "guid": "g-bool",
                "unit": "millimeters",
                "geometry": {"DC": True},
            },
        ]
        tools, _ = library_reader.parse_tools(raw)
        self.assertEqual(tools[0]["diameter_mm"], 12.7)
        self.assertIsNone(tools[1]["diameter_mm"])


if __name__ == "__main__":
    unittest.main()
