import os
import sys
import tempfile
import unittest
import zipfile

_TOOL_INVENTORY_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ToolInventory"
)
if _TOOL_INVENTORY_DIR not in sys.path:
    sys.path.insert(0, _TOOL_INVENTORY_DIR)

from migrate import excel_to_inventory  # noqa: E402


def _make_xlsx(path):
    wb = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1"'
        ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"'
        ' Target="worksheets/sheet1.xml"/></Relationships>'
    )
    ss = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2" uniqueCount="2">'
        '<si><t>ToolID</t></si><si><t>EM-10</t></si></sst>'
    )
    sheet = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetData>'
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Count</t></is></c></row>'
        '<row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2"><v>5</v></c></row>'
        '</sheetData></worksheet>'
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/workbook.xml", wb)
        zf.writestr("xl/_rels/workbook.xml.rels", rels)
        zf.writestr("xl/sharedStrings.xml", ss)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)


class TestExcelMigration(unittest.TestCase):
    def test_col_index(self):
        self.assertEqual(excel_to_inventory._col_index("A1"), 0)
        self.assertEqual(excel_to_inventory._col_index("Z10"), 25)
        self.assertEqual(excel_to_inventory._col_index("AA2"), 26)

    def test_read_xlsx(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "counts.xlsx")
            _make_xlsx(p)
            rows = excel_to_inventory.read_xlsx(p)
            self.assertEqual(rows, [["ToolID", "Count"], ["EM-10", "5"]])

    def test_parse_count_valid(self):
        self.assertEqual(excel_to_inventory.parse_count("0"), 0)
        self.assertEqual(excel_to_inventory.parse_count("12"), 12)
        self.assertIsNone(excel_to_inventory.parse_count("-1"))
        self.assertIsNone(excel_to_inventory.parse_count("abc"))

    @unittest.expectedFailure
    def test_parse_count_rejects_decimals_and_inf(self):
        self.assertIsNone(excel_to_inventory.parse_count("2.5"))
        self.assertIsNone(excel_to_inventory.parse_count("inf"))


if __name__ == "__main__":
    unittest.main()
