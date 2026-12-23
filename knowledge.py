"""Ingest a trusted local runbook directory and search its current versions offline."""
import argparse
import hashlib
import re
import sqlite3
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "data" / "knowledge_base"
STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "can", "could", "did", "do", "does", "for", "from", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "our", "should", "that", "the", "their", "this", "to", "was", "what", "when", "where", "which", "who", "why", "will", "with", "would", "you", "your", "have", "has", "not", "work", "working", "please", "help", "about"}


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "head"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "head"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def read_document(file):
    if file.stat().st_size > 2_000_000:
        raise ValueError(f"Runbook exceeds size limit: {file.name}")
    if file.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(file)
        if reader.is_encrypted or len(reader.pages) > 64:
            raise ValueError(f"Unsupported PDF: {file.name}")
        body = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        body = file.read_text(encoding="utf-8-sig")
        if file.suffix.lower() == ".html":
            parser = VisibleText()
            parser.feed(body)
            parser.close()
            body = "\n".join(parser.parts)
    body = body.strip()
    if not body or len(body) > 2_000_000:
        raise ValueError(f"Empty or oversized runbook: {file.name}")
    return body


def ingest(db, folder):
    """Synchronize a single corpus; keep historical documents for citation lookup."""
    if not folder.is_dir():
        raise ValueError(f"Runbook directory not found: {folder}")
    files = sorted(f for f in folder.iterdir() if f.is_file() and not f.is_symlink()
                   and f.suffix.lower() in {".md", ".txt", ".html", ".pdf"})
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS documents (
            path TEXT NOT NULL, version INTEGER NOT NULL, digest TEXT NOT NULL,
            body TEXT NOT NULL, PRIMARY KEY(path, version))""")
        db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS current_index USING fts5(
            path UNINDEXED, version UNINDEXED, title, body, tokenize='porter unicode61')""")
        indexed = dict(db.execute("SELECT path, version FROM current_index"))
        for file in files:
            body = read_document(file)
            digest = hashlib.sha256(body.encode()).hexdigest()
            previous = db.execute(
                "SELECT version, digest FROM documents WHERE path=? ORDER BY version DESC LIMIT 1",
                (file.name,),
            ).fetchone()
            version = previous[0] if previous else 0
            if not previous or previous[1] != digest:
                version += 1
                db.execute("INSERT INTO documents VALUES (?, ?, ?, ?)",
                           (file.name, version, digest, body))
            if indexed.pop(file.name, None) != version:
                db.execute("DELETE FROM current_index WHERE path=?", (file.name,))
                title = body.splitlines()[0].lstrip("# ")[:160]
                db.execute("INSERT INTO current_index VALUES (?, ?, ?, ?)",
                           (file.name, version, title, body))
        db.executemany("DELETE FROM current_index WHERE path=?", [(name,) for name in indexed])


def search(db, query, document=None):
    terms = [t for t in re.findall(r"[^\W_]+", query.casefold()) if t not in STOP_WORDS]
    expression = " OR ".join(f'"{term}"' for term in dict.fromkeys(terms[:48]))
    if not expression:
        return []
    rows = db.execute("""SELECT bm25(current_index, 0, 0, 4, 1), path, version, body
        FROM current_index WHERE current_index MATCH ? AND (? IS NULL OR path=?)
        ORDER BY 1, path""", (expression, document, document))
    hits, seen = [], set()
    for rank, path, version, body in rows:
        if body not in seen:
            hits.append((-rank, f"{path}@v{version}", body))
            seen.add(body)
        if len(hits) == 5:
            break
    return hits


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--db", default="supportiq.sqlite")
    args = parser.parse_args()
    with closing(sqlite3.connect(args.db)) as connection:
        ingest(connection, ROOT)
        results = search(connection, args.query)
        print("\n".join(f"[{ref}]\n{body}" for _, ref, body in results) or "No matching evidence.")

def preview_upload(name, payload):
    """Preview an untrusted text runbook; never write a user upload to the search corpus."""
    if len(payload) > 128 * 1024:
        raise ValueError("Preview is limited to 128 KiB")
    suffix = Path(name).suffix.casefold()
    if suffix not in {".md", ".txt", ".html"}:
        raise ValueError("Use a Markdown, plain text or HTML file")
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ValueError("Use a UTF-8 text file") from exc
    if any(ord(ch) < 32 and ch not in "\n\r\t" for ch in text):
        raise ValueError("Binary content is not supported")
    if suffix == ".html":
        parser = VisibleText()
        parser.feed(text)
        parser.close()
        text = "\n".join(parser.parts)
    if not text.strip():
        raise ValueError("No visible text to preview")
    return text.strip()
