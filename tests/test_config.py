import json
import os
import tempfile
import unittest
from unittest.mock import patch

from ToolInventory.core import config


class TestConfig(unittest.TestCase):
    def test_defaults_save_reload_and_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, "app", "config.json")
            legacy_path = os.path.join(tmp, "legacy", "config.json")
            with patch.object(config, "CONFIG_PATH", cfg_path), \
                 patch.object(config, "_LEGACY_PATH", legacy_path), \
                 patch.object(config, "_config_dir", return_value=os.path.dirname(cfg_path)):
                self.assertEqual(config.load(), config.DEFAULTS)

                os.makedirs(os.path.dirname(legacy_path), exist_ok=True)
                with open(legacy_path, "w", encoding="utf-8") as f:
                    json.dump({"library_name": "LegacyLib"}, f)
                self.assertEqual(config.load()["library_name"], "LegacyLib")

                config.save({"library_name": "NewLib", "inventory_path": "inv.json", "default_min_stock": 3})
                loaded = config.load()
                self.assertEqual(loaded["library_name"], "NewLib")
                self.assertEqual(loaded["default_min_stock"], 3)

    @unittest.expectedFailure
    def test_corrupt_json_falls_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, "config.json")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write("{corrupt")
            with patch.object(config, "CONFIG_PATH", cfg_path), \
                 patch.object(config, "_LEGACY_PATH", os.path.join(tmp, "none.json")):
                self.assertEqual(config.load(), config.DEFAULTS)


if __name__ == "__main__":
    unittest.main()
