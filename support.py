"""Shared services for the local offline demonstration."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from time import perf_counter

from knowledge import ROOT, ingest, search
from semantic import MODEL_FOLDER, Reranker, SemanticIndex
from tickets import TicketStore
from tool_registry import Tools
from workflow import build_workflow


class Support:
    def __init__(self):
        self.workflow = build_workflow(self.lookup)
        self.kb_path = Path(os.getenv("SUPPORTIQ_KB_PATH", "supportiq.sqlite"))
        self.tickets = TicketStore(os.getenv("DATABASE_URL", "sqlite:///tickets.sqlite"))
        self.tools = Tools(self)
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

    def lookup(self, question, document=None):
        if not 1 <= len(question.strip()) <= 2000:
            raise ValueError("Enter a question between 1 and 2000 characters")
        with closing(sqlite3.connect(self.kb_path)) as db:
            rows = (self.index.query(db, question, self.mode, document) if self.index
                    else search(db, question, document))
            return [{"citation": ref, "excerpt": body} for _, ref, body in rows]

    def chat(self, token, request_id, question):
        def run(state):
            command, _, argument = state["question"].partition(" ")
            if not command.startswith("/"):
                return self.workflow.invoke(state)
            actions = {
                "/create": ("create_ticket", {"request_id": request_id, "subject": argument}),
                "/ticket": ("get_ticket_status", {"ticket_id": argument}),
                "/escalate": ("request_human_approval", {"ticket_id": argument}),
                "/account": ("check_user_account", {}),
                "/diagnostics": ("run_network_diagnostics", {}),
                "/similar": ("detect_duplicate_ticket", {"subject": argument}),
            }
            if command not in actions:
                return {**state, "topic": "", "answer": "Available commands: " + ", ".join(actions),
                        "tool": "none", "citations": []}
            name, args = actions[command]
            try:
                result = self.tools.execute(token, name, args)
                status = "ok"
                details = [", ".join(f"{k}: {v}" for k, v in r.items()) for r in result["records"]]
                answer = "\n".join([result["summary"], *details])
                if command == "/escalate":
                    answer += "\nReview the proposed team under My tickets."
            except (ValueError, LookupError):
                status = "rejected"
                answer = "No action completed. Check the arguments and that the ticket belongs to you."
            return {**state, "topic": "", "answer": answer, "tool": name, "citations": [], "tool_status": status}

        def timed_run(state):
            start = perf_counter()
            result = run(state)
            result["elapsed_ms"] = round((perf_counter() - start) * 1000, 2)
            result.setdefault("tool_status", "not called" if result["tool"] == "none" else "ok")
            return result

        return self.tickets.chat(token, request_id, question, timed_run)

    def catalog(self):
        with closing(sqlite3.connect(self.kb_path)) as db:
            rows = db.execute("""SELECT c.path, c.version, c.title, c.body, d.digest
                FROM current_index c JOIN documents d USING(path, version) ORDER BY c.path""")
            return [{"document": name, "version": version, "title": title, "body": body,
                     "digest": digest} for name, version, title, body, digest in rows]

    def citation(self, reference):
        import re

        from semantic import chunks

        match = re.fullmatch(r"(.+)@v([1-9]\d{0,8})(?:#chunk-([1-9]\d{0,8}))?", reference)
        if not match:
            raise LookupError("Unknown citation")
        path, version, part = match.groups()
        with closing(sqlite3.connect(self.kb_path)) as db:
            row = db.execute("""SELECT body, digest, EXISTS(SELECT 1 FROM current_index c
                WHERE c.path=d.path AND c.version=d.version) FROM documents d
                WHERE path=? AND version=?""", (path, int(version))).fetchone()
        if row is None:
            raise LookupError("Unknown citation")
        body, digest, current = row
        if part:
            body = next((text for i, text in enumerate(chunks(body), 1) if i == int(part)), None)
            if body is None:
                raise LookupError("Unknown citation chunk")
        return {"citation": reference, "current": bool(current), "digest": digest, "excerpt": body}
