import os
import tempfile
import unittest
from unittest.mock import patch

from ToolInventory.commands import EditCount
from ToolInventory.core import inventory_store


class TestEditCount(unittest.TestCase):
    def test_validation_and_apply(self):
        ok, msg = EditCount.apply_edit({}, "t1", 1, 1)
        self.assertFalse(ok)
        self.assertIn("not configured", msg)

        ok, _ = EditCount.apply_edit({"inventory_path": "x.json"}, "", 1, 1)
        self.assertFalse(ok)

        ok, _ = EditCount.apply_edit({"inventory_path": "x.json"}, "t1", "abc", 1)
        self.assertFalse(ok)

        ok, _ = EditCount.apply_edit({"inventory_path": "x.json"}, "t1", -2, 1)
        self.assertFalse(ok)

        ok, _ = EditCount.apply_edit({"inventory_path": "x.json"}, "t1", 0, -1)
        self.assertFalse(ok)

        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "inv.json")
            ok, msg = EditCount.apply_edit({"inventory_path": p}, "t1", 4, 2)
            self.assertTrue(ok)
            self.assertEqual(msg, "")
            self.assertEqual(inventory_store.read_inventory(p)["tools"]["t1"]["on_hand"], 4)

    def test_lock_held_returns_false(self):
        with patch.object(inventory_store, "update_tool", side_effect=inventory_store.LockHeldError("host2")):
            ok, msg = EditCount.apply_edit({"inventory_path": "x.json"}, "t1", 1, 1)
            self.assertFalse(ok)
            self.assertIn("host2", msg)


if __name__ == "__main__":
    unittest.main()
