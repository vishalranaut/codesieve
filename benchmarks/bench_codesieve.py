"""Benchmark CodeSieve AST indexing and query speed."""
import tempfile
import time
from pathlib import Path

from codesieve import IncrementalCodeIndex, search_symbols


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i in range(100):
            (root / f"mod_{i}.py").write_text(
                f"class Service{i}:\n    def process_{i}(self, x):\n        if x > 0:\n            return validate(x)\n        return 0\n",
                encoding="utf-8",
            )
        idx = IncrementalCodeIndex()
        t0 = time.perf_counter()
        st1 = idx.index_directory(root)
        t1 = time.perf_counter()
        st2 = idx.index_directory(root)
        t2 = time.perf_counter()
        hits = search_symbols(idx, "kind:method calls:validate process", limit=10)
        t3 = time.perf_counter()
        idx.close()
        print(f"Cold index 100 files: {(t1-t0)*1000:.2f} ms ({st1}) | Incremental noop: {(t2-t1)*1000:.2f} ms ({st2}) | Search: {(t3-t2)*1000:.2f} ms ({len(hits)} hits)")


if __name__ == "__main__":
    main()
