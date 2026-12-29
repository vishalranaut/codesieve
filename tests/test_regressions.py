import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from codesieve import IncrementalCodeIndex, search_symbols


class LimitTests(unittest.TestCase):
    def test_nonpositive_limits_never_return_hits(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "sample.py").write_text("def first(): pass\ndef second(): pass\n")
            index = IncrementalCodeIndex(root / "index.db")
            try:
                index.index_directory(root)
                self.assertEqual(len(search_symbols(index, "kind:function")), 2)
                for limit in (0, -1):
                    self.assertEqual(search_symbols(index, "kind:function", limit=limit), [])
            finally:
                index.close()

