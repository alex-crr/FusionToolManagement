import os
import tempfile
import unittest

from ToolInventory.core import branch_info


class TestBranchInfo(unittest.TestCase):
    def test_regular_git_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, ".git"))
            with open(os.path.join(tmp, ".git", "HEAD"), "w", encoding="utf-8") as f:
                f.write("ref: refs/heads/dev\n")
            self.assertEqual(branch_info.read_git_branch(tmp), "dev")
            self.assertEqual(branch_info.dev_branch(tmp), "dev")
            self.assertEqual(branch_info.label("View Inventory", tmp), "View Inventory [dev]")
            self.assertEqual(branch_info.id_suffix(tmp), "_dev")
            self.assertEqual(branch_info.scoped_id("toolInventoryView", tmp), "toolInventoryView_dev")

    def test_worktree_git_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            wt = os.path.join(tmp, "wt")
            gdir = os.path.join(tmp, "gitdir")
            os.makedirs(wt)
            os.makedirs(gdir)
            with open(os.path.join(wt, ".git"), "w", encoding="utf-8") as f:
                f.write("gitdir: ../gitdir\n")
            with open(os.path.join(gdir, "HEAD"), "w", encoding="utf-8") as f:
                f.write("ref: refs/heads/dev-next\n")
            self.assertEqual(branch_info.read_git_branch(wt), "dev-next")

    def test_main_and_master_are_production(self):
        for branch in ("main", "master"):
            with tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, ".git"))
                with open(os.path.join(tmp, ".git", "HEAD"), "w", encoding="utf-8") as f:
                    f.write(f"ref: refs/heads/{branch}\n")
                self.assertEqual(branch_info.dev_branch(tmp), "")
                self.assertEqual(branch_info.label("View Inventory", tmp), "View Inventory")
                self.assertEqual(branch_info.id_suffix(tmp), "")

    def test_missing_git_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(branch_info.read_git_branch(tmp), "")


if __name__ == "__main__":
    unittest.main()
