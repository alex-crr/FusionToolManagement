import os
import tempfile
import time
import unittest

from ToolInventory.core import inventory_store


class TestInventoryStore(unittest.TestCase):
    def test_missing_file_returns_empty_doc(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc = inventory_store.read_inventory(os.path.join(tmp, "missing.json"))
            self.assertEqual(doc["tools"], {})
            self.assertEqual(doc["schema_version"], inventory_store.SCHEMA_VERSION)

    def test_update_tool_writes_and_releases_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "inv.json")
            doc = inventory_store.update_tool(p, "tool-1", 5, 2)
            self.assertEqual(doc["tools"]["tool-1"], {"on_hand": 5, "min_stock": 2})
            self.assertFalse(os.path.exists(p + ".lock"))
            reloaded = inventory_store.read_inventory(p)
            self.assertEqual(reloaded["tools"]["tool-1"]["on_hand"], 5)

    def test_active_lock_raises_lock_held_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "inv.json")
            with open(p + ".lock", "w", encoding="utf-8") as f:
                f.write("other-host 2026-12-07T08:00:00Z")
            with self.assertRaises(inventory_store.LockHeldError):
                inventory_store.update_tool(p, "tool-1", 1, 1)

    def test_stale_lock_is_recovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "inv.json")
            lock = p + ".lock"
            with open(lock, "w", encoding="utf-8") as f:
                f.write("dead-host 2020-01-01T00:00:00Z")
            old = time.time() - (inventory_store.LOCK_STALE_SECONDS + 10)
            os.utime(lock, (old, old))
            doc = inventory_store.update_tool(p, "tool-1", 3, 1)
            self.assertEqual(doc["tools"]["tool-1"]["on_hand"], 3)
            self.assertFalse(os.path.exists(lock))

    @unittest.expectedFailure
    def test_update_tool_creates_missing_parent_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "nested", "dir", "inv.json")
            doc = inventory_store.update_tool(p, "tool-1", 2, 1)
            self.assertEqual(doc["tools"]["tool-1"]["on_hand"], 2)


if __name__ == "__main__":
    unittest.main()
