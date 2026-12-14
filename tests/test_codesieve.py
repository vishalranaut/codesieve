"""Tests for CodeSieve AST extraction, incremental indexing, and structural DSL search."""
import tempfile
import unittest
from pathlib import Path

from codesieve import IncrementalCodeIndex, extract_symbols, search_symbols


class TestCodeSieve(unittest.TestCase):
    def test_extract_symbols_and_complexity(self) -> None:
        src = '''
class Engine:
    def run(self, x: int) -> int:
        """Execute engine step."""
        if x > 0 and x < 10:
            return helper(x)
        return 0
'''
        syms = extract_symbols("engine.py", src)
        names = {s.name: s for s in syms}
        self.assertEqual(names["Engine"].kind, "class")
        self.assertEqual(names["Engine.run"].kind, "method")
        self.assertGreaterEqual(names["Engine.run"].complexity, 3)
        self.assertIn("helper", names["Engine.run"].calls)

    def test_incremental_reindex_and_dsl_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.py").write_text("def validate_token(t):\n    if t:\n        return parse(t)\n    return None\n", encoding="utf-8")
            (p / "b.py").write_text("async def fetch_data():\n    return 1\n", encoding="utf-8")

            idx = IncrementalCodeIndex(p / "idx.db")
            st1 = idx.index_directory(p)
            self.assertEqual(st1, {"indexed": 2, "skipped": 0, "removed": 0})

            st2 = idx.index_directory(p)
            self.assertEqual(st2, {"indexed": 0, "skipped": 2, "removed": 0})

            hits = search_symbols(idx, "kind:function calls:parse token")
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0].symbol.name, "validate_token")

            (p / "b.py").unlink()
            st3 = idx.index_directory(p)
            self.assertEqual(st3["removed"], 1)
            idx.close()


if __name__ == "__main__":
    unittest.main()
