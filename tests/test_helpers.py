"""Testes dos helpers do Sunny (sem abrir a interface Tkinter)."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

tk = types.ModuleType("tkinter")
for sub in ("filedialog", "messagebox", "simpledialog", "ttk"):
    mod = types.ModuleType(f"tkinter.{sub}")
    setattr(tk, sub, mod)
    sys.modules[f"tkinter.{sub}"] = mod
sys.modules["tkinter"] = tk
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402


class HumanSizeTests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(main.human_size(0), "0 B")
        self.assertEqual(main.human_size(512), "512 B")
        self.assertEqual(main.human_size(1024), "1.0 KB")
        self.assertEqual(main.human_size(1536), "1.5 KB")
        self.assertEqual(main.human_size(1024 ** 2), "1.0 MB")
        self.assertEqual(main.human_size(5 * 1024 ** 3), "5.0 GB")

    def test_caps_at_tb(self):
        self.assertTrue(main.human_size(1024 ** 5).endswith(" TB"))


class FolderSizeTests(unittest.TestCase):
    def test_sums_files_and_counts_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_bytes(b"x" * 10)
            sub = root / "sub"
            sub.mkdir()
            (sub / "b.txt").write_bytes(b"y" * 5)
            total, count = main.folder_size(root)
            self.assertEqual(total, 15)
            self.assertEqual(count, 3)  # a.txt, sub, sub/b.txt

    def test_budget_bounds_the_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(20):
                (root / f"f{i}.txt").write_bytes(b"z")
            _, count = main.folder_size(root, budget=5)
            self.assertEqual(count, 5)

    def test_missing_folder_is_zero(self):
        self.assertEqual(main.folder_size(Path("/nao/existe/sunny")), (0, 0))

    @unittest.skipUnless(hasattr(os, "symlink"), "sem symlink")
    def test_symlinks_are_not_followed_or_counted_as_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real = root / "real.txt"
            real.write_bytes(b"x" * 100)
            try:
                (root / "link.txt").symlink_to(real)
            except OSError:
                self.skipTest("symlink não permitido")
            total, _ = main.folder_size(root)
            self.assertEqual(total, 100)


class SuffixTests(unittest.TestCase):
    def test_preview_suffix_sets_are_disjoint_and_lowercase(self):
        self.assertFalse(main.TEXT_SUFFIXES & main.IMAGE_SUFFIXES)
        for suffix in main.TEXT_SUFFIXES | main.IMAGE_SUFFIXES:
            self.assertTrue(suffix.startswith("."))
            self.assertEqual(suffix, suffix.lower())


if __name__ == "__main__":
    unittest.main()
