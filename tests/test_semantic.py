import sqlite3
import unittest
from contextlib import closing
from unittest.mock import Mock, patch

import numpy as np

from knowledge import ROOT, ingest
from semantic import SemanticIndex, chunks


class SemanticTests(unittest.TestCase):
    def test_refresh_and_exact_source(self):
        index = SemanticIndex("fixture")
        index.embed = Mock(side_effect=lambda texts: np.tile(np.array([1, 0], dtype=np.float32), (len(texts), 1)))
        with closing(sqlite3.connect(":memory:")) as db, patch("semantic.httpx.get") as response:
            response.return_value.json.return_value = {"models": [{"name": "fixture", "digest": "abc"}]}
            ingest(db, ROOT)
            index.sync(db)
            count = index.embed.call_count
            index.sync(db)
            self.assertEqual(index.embed.call_count, count)
            result = index.query(db, "MFA", "hybrid")[0]
            self.assertEqual(result[1], "mfa.md@v1#chunk-1")
            self.assertIn(result[2], (ROOT / "mfa.md").read_text(encoding="utf-8-sig"))
            db.execute("DELETE FROM current_index WHERE path='mfa.md'")
            self.assertFalse(any("mfa.md" in ref for _, ref, _ in index.query(db, "MFA", "hybrid")))

    def test_chunk_boundaries(self):
        body = " ".join(str(i) for i in range(301))
        parts = list(chunks(body))
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(p in body for p in parts))
        self.assertTrue(parts[-1].endswith("300"))
