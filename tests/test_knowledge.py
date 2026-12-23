import sqlite3
import tempfile
import unittest
from contextlib import closing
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

    def test_pdf_runbook(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        with tempfile.TemporaryDirectory() as folder, closing(sqlite3.connect(":memory:")) as db:
            root = Path(folder)
            writer = PdfWriter()
            page = writer.add_blank_page(width=200, height=100)
            font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                     NameObject("/Subtype"): NameObject("/Type1"),
                                     NameObject("/BaseFont"): NameObject("/Helvetica")})
            page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): font})})
            stream = DecodedStreamObject()
            stream.set_data(b"BT /F1 10 Tf 10 50 Td (Printer queue) Tj ET")
            page[NameObject("/Contents")] = writer._add_object(stream)
            writer.write(root / "printer.pdf")
            ingest(db, root)
            self.assertEqual(search(db, "printer")[0][1:], ("printer.pdf@v1", "Printer queue"))

    def test_preview_is_text_only_and_bounded(self):
        from knowledge import preview_upload

        self.assertEqual(preview_upload("a.html", b"<main>Printer</main><script>noise</script>"), "Printer")
        for name, payload in [("a.txt", b"x"*131073), ("a.md", b"a\0b"), ("a.pdf", b"untested"),
                              ("a.txt", b"\xff"), ("a.html", b"<style>hidden</style>")]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                preview_upload(name, payload)
