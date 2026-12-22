"""Shared services for the local offline demonstration."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from semantic import MODEL_FOLDER, Reranker, SemanticIndex
from knowledge import ROOT, ingest, search
from tickets import TicketStore
from workflow import build_workflow


class Support:
    def __init__(self):
        self.workflow = build_workflow(self.lookup)
        self.kb_path = Path(os.getenv("SUPPORTIQ_KB_PATH", "supportiq.sqlite"))
        self.tickets = TicketStore(os.getenv("DATABASE_URL", "sqlite:///tickets.sqlite"))
        self.mode = os.getenv("SUPPORTIQ_RETRIEVAL", "lexical")
        if self.mode not in {"lexical", "dense", "hybrid", "rerank"}:
            raise ValueError("Invalid SUPPORTIQ_RETRIEVAL setting")
        self.index = None
        with closing(sqlite3.connect(self.kb_path)) as db:
            ingest(db, ROOT)
            if self.mode != "lexical":
                model = os.environ["SUPPORTIQ_EMBED_MODEL"]
                reranker = Reranker(MODEL_FOLDER) if self.mode == "rerank" else None
                self.index = SemanticIndex(model, reranker)
                self.index.sync(db)

    def lookup(self, question):
        if not 1 <= len(question.strip()) <= 2000:
            raise ValueError("Enter a question between 1 and 2000 characters")
        with closing(sqlite3.connect(self.kb_path)) as db:
            rows = self.index.query(db, question, self.mode) if self.index else search(db, question)
            return [{"citation": ref, "excerpt": body} for _, ref, body in rows]

    def chat(self, token, request_id, question):
        return self.tickets.chat(token, request_id, question, self.workflow.invoke)

    def catalog(self):
        with closing(sqlite3.connect(self.kb_path)) as db:
            rows = db.execute("""SELECT c.path, c.version, c.title, c.body, d.digest
                FROM current_index c JOIN documents d USING(path, version) ORDER BY c.path""")
            return [{"document": name, "version": version, "title": title, "body": body,
                     "digest": digest} for name, version, title, body, digest in rows]
