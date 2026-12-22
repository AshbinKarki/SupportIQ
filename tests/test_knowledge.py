from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from knowledge import ingest, search


class KnowledgeTest(unittest.TestCase):
    def test_incremental_versions_and_abstention(self):
        with tempfile.TemporaryDirectory() as directory, closing(sqlite3.connect(":memory:")) as db:
            root = Path(directory)
            file = root / "a.md"
            file.write_text("Old policy")
            ingest(db, root)
            ingest(db, root)
            file.write_text("New policy")
            ingest(db, root)
            self.assertEqual(db.execute("SELECT count(*) FROM documents").fetchone(), (2,))
            self.assertEqual(search(db, "old"), [])
            self.assertEqual(search(db, "new")[0][1], "a.md@v2")

    def test_withdrawal_and_transactional_recovery(self):
        with tempfile.TemporaryDirectory() as directory, closing(sqlite3.connect(":memory:")) as db:
            root = Path(directory)
            page = root / "guide.html"
            page.write_text("<head>private</head><main>Printer queue</main>")
            ingest(db, root)
            self.assertFalse(search(db, "private"))
            self.assertEqual(search(db, "printer")[0][1], "guide.html@v1")
            page.write_text("Outlook")
            (root / "z.txt").write_text(" ")
            with self.assertRaises(ValueError):
                ingest(db, root)
            self.assertTrue(search(db, "printer"))
            page.unlink()
            (root / "z.txt").unlink()
            ingest(db, root)
            self.assertFalse(search(db, "printer"))
            self.assertEqual(db.execute("SELECT count(*) FROM documents").fetchone(), (1,))

    def test_corpus_relevance(self):
        from knowledge import ROOT

        with closing(sqlite3.connect(":memory:")) as db:
            ingest(db, ROOT)
            self.assertFalse(search(db, "What is the cafeteria menu?"))
            self.assertEqual(search(db, "Unexpected MFA prompts")[0][1], "mfa.md@v1")
            self.assertEqual(search(db, "Outlook sync")[0][1], "email.md@v1")
