"""Shared services for the local offline demonstration."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from knowledge import ROOT, ingest, search
from tickets import TicketStore
from workflow import build_workflow


class Support:
    def __init__(self):
        self.workflow = build_workflow(self.lookup)
        self.kb_path = Path(os.getenv("SUPPORTIQ_KB_PATH", "supportiq.sqlite"))
        self.tickets = TicketStore(os.getenv("DATABASE_URL", "sqlite:///tickets.sqlite"))
        with closing(sqlite3.connect(self.kb_path)) as db:
            ingest(db, ROOT)

    def lookup(self, question):
        if not 1 <= len(question.strip()) <= 2000:
            raise ValueError("Enter a question between 1 and 2000 characters")
        with closing(sqlite3.connect(self.kb_path)) as db:
            return [{"citation": ref, "excerpt": body} for _, ref, body in search(db, question)]

    def chat(self, token, request_id, question):
        return self.tickets.chat(token, request_id, question, self.workflow.invoke)
